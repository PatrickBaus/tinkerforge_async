"""
Tests of the detection of a host, that vanished without closing the connection. The operating system does it with TCP
keepalive. If it does not support it, the connection probes the host itself.
"""

import asyncio
import errno
import logging
import re
import socket
from typing import Any

import pytest

from tinkerforge_async import IPConnectionAsync
from tinkerforge_async.ip_connection import (
    DEFAULT_KEEPALIVE_COUNT,
    DEFAULT_KEEPALIVE_IDLE,
    DEFAULT_KEEPALIVE_INTERVAL,
    Flags,
    NotConnectedError,
    enable_tcp_keepalive,
)

from .fake_brickd import FakeBrickd, Packet, callback, reply
from .fake_connection import run

HOST = "127.0.0.1"
PROBE = 255  # The function id of the probe, that is sent to the Brick Daemon (uid 1)
LOGGER = "tinkerforge_async.ip_connection"


def brick_daemon(flags: int = Flags.FUNCTION_NOT_SUPPORTED.value) -> Any:
    """A Brick Daemon, that answers all requests to its own uid 1, like the real one, with FUNCTION_NOT_SUPPORTED."""
    return lambda request: reply(request, flags=flags) if request.uid == 1 and request.response_expected else None


def options_of(connection: IPConnectionAsync) -> tuple[int, int, int, int, int]:
    """The keepalive options of the socket of a connection"""
    sock = getattr(connection, "_IPConnectionAsync__writer").get_extra_info("socket")
    return (
        sock.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE),
        sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE),
        sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL),
        sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT),
        sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_USER_TIMEOUT),
    )


@pytest.fixture(name="unsupported")
def unsupported_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    """An operating system, that cannot set the timings of TCP keepalive."""
    for name in (
        "TCP_KEEPIDLE",
        "TCP_KEEPALIVE",
        "TCP_KEEPINTVL",
        "TCP_KEEPCNT",
        "TCP_USER_TIMEOUT",
        "SIO_KEEPALIVE_VALS",
    ):
        monkeypatch.delattr(socket, name, raising=False)


class FakeSocket:
    """Records the options, that are set."""

    def __init__(self, failing: tuple[int, ...] = ()) -> None:
        self.options: dict[tuple[int, int], int] = {}
        self.failing = failing

    def setsockopt(self, level: int, option: int, value: int) -> None:
        if option in self.failing:
            raise OSError(errno.ENOPROTOOPT, "Protocol not available")
        self.options[level, option] = value

    def fileno(self) -> int:
        return -1


# ----------------------------------------------------------------------------------------------------------------------
# TCP keepalive of the operating system
# ----------------------------------------------------------------------------------------------------------------------
@pytest.mark.skipif(not hasattr(socket, "TCP_KEEPIDLE"), reason="Linux only")
def test_keepalive_is_enabled_on_the_socket() -> None:
    """The options are set on the socket of the connection. Without other settings, the defaults are used."""

    async def scenario(**settings: Any) -> tuple[int, int, int, int, int]:
        async with FakeBrickd() as brickd, IPConnectionAsync(HOST, brickd.port, **settings) as connection:
            return options_of(connection)

    assert (DEFAULT_KEEPALIVE_IDLE, DEFAULT_KEEPALIVE_INTERVAL, DEFAULT_KEEPALIVE_COUNT) == (10, 5, 3)
    assert run(scenario()) == (1, 10, 5, 3, 25000)
    assert run(scenario(keepalive_idle=30, keepalive_interval=2.4, keepalive_count=7)) == (1, 30, 2, 7, 44000)


@pytest.mark.skipif(not hasattr(socket, "TCP_KEEPIDLE"), reason="Linux only")
def test_the_host_is_not_probed_if_the_operating_system_supports_keepalive() -> None:
    """The operating system takes care of the connection, so no packets are sent."""

    async def scenario() -> list[Packet]:
        async with FakeBrickd(brick_daemon()) as brickd:
            async with IPConnectionAsync(HOST, brickd.port, keepalive_idle=0.01) as connection:
                await asyncio.sleep(0.1)
                assert connection.is_connected
            return brickd.received

    assert not run(scenario())


def test_keepalive_on_linux(monkeypatch: pytest.MonkeyPatch, unsupported: None) -> None:
    """The operating system takes whole seconds. They are at least one second."""
    del unsupported
    monkeypatch.setattr(socket, "TCP_KEEPIDLE", 4, raising=False)
    monkeypatch.setattr(socket, "TCP_KEEPINTVL", 5, raising=False)
    monkeypatch.setattr(socket, "TCP_KEEPCNT", 6, raising=False)
    monkeypatch.setattr(socket, "TCP_USER_TIMEOUT", 18, raising=False)
    sock = FakeSocket()
    assert enable_tcp_keepalive(sock, 0.2, 1.6, 0)
    assert sock.options == {
        (socket.SOL_SOCKET, socket.SO_KEEPALIVE): 1,
        (socket.IPPROTO_TCP, 4): 1,
        (socket.IPPROTO_TCP, 5): 2,
        (socket.IPPROTO_TCP, 6): 1,
        # The data may stay unacknowledged as long as keepalive waits, in milliseconds of the rounded values
        (socket.IPPROTO_TCP, 18): 3000,
    }


def test_keepalive_on_macos(monkeypatch: pytest.MonkeyPatch, unsupported: None) -> None:
    """
    macOS calls the idle time TCP_KEEPALIVE. It has no TCP_USER_TIMEOUT, so data, that is not acknowledged, would be
    retransmitted for minutes. The probe of the application must detect it, so keepalive does not count as configured.
    """
    del unsupported
    monkeypatch.setattr(socket, "TCP_KEEPALIVE", 0x10, raising=False)
    monkeypatch.setattr(socket, "TCP_KEEPINTVL", 0x101, raising=False)
    monkeypatch.setattr(socket, "TCP_KEEPCNT", 0x102, raising=False)
    sock = FakeSocket()
    assert not enable_tcp_keepalive(sock, 10, 5, 3)
    assert sock.options == {
        (socket.SOL_SOCKET, socket.SO_KEEPALIVE): 1,
        (socket.IPPROTO_TCP, 0x10): 10,
        (socket.IPPROTO_TCP, 0x101): 5,
        (socket.IPPROTO_TCP, 0x102): 3,
    }


def test_keepalive_cannot_be_enabled() -> None:
    """Nothing else is tried, if the socket does not support keepalive at all."""
    sock = FakeSocket(failing=(socket.SO_KEEPALIVE,))
    assert not enable_tcp_keepalive(sock, 10, 5, 3)
    assert not sock.options


def test_an_option_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """The keepalive is enabled, but the operating system does not detect a dead peer in time."""
    monkeypatch.setattr(socket, "TCP_KEEPCNT", 0x102, raising=False)
    sock = FakeSocket(failing=(0x102,))
    assert not enable_tcp_keepalive(sock, 10, 5, 3)
    assert sock.options[socket.SOL_SOCKET, socket.SO_KEEPALIVE] == 1


@pytest.mark.parametrize("error", [None, OSError(errno.EINVAL, "Invalid argument")])
def test_keepalive_on_old_windows(monkeypatch: pytest.MonkeyPatch, unsupported: None, error: OSError | None) -> None:
    """
    Windows before Windows 10 version 1709 sets the idle time and the interval in milliseconds with an ioctl. The number
    of probes cannot be set, so the connection probes the host as well. The socket of the connection is not closed.
    """
    del unsupported
    calls: list[tuple[int, Any]] = []
    detached: list[bool] = []

    def ioctl(_sock: socket.socket, control: int, values: Any) -> None:
        calls.append((control, values))
        if error is not None:
            raise error

    def detach(sock: socket.socket) -> int:
        detached.append(True)
        return real_detach(sock)

    real_detach = socket.socket.detach

    monkeypatch.setattr(socket, "SIO_KEEPALIVE_VALS", 0x98000004, raising=False)
    monkeypatch.setattr(socket.socket, "ioctl", ioctl, raising=False)
    monkeypatch.setattr(socket.socket, "detach", detach)
    with socket.socket() as sock:
        assert not enable_tcp_keepalive(sock, 10, 5.5, 3)
        assert sock.getsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE) == 1
    assert calls == [(0x98000004, (1, 10000, 5500))]
    assert detached == [True]


# ----------------------------------------------------------------------------------------------------------------------
# The connection probes the host, if the operating system cannot
# ----------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "flags", [Flags.FUNCTION_NOT_SUPPORTED.value, Flags.INVALID_PARAMETER.value, Flags.OK.value], ids=str
)
def test_an_idle_host_is_probed(unsupported: None, caplog: pytest.LogCaptureFixture, flags: int) -> None:
    """
    The Brick Daemon is asked for its identity, which it does not support. Any answer shows, that the host is alive.
    The connection stays open.
    """
    del unsupported

    async def scenario() -> list[Packet]:
        async with FakeBrickd(brick_daemon(flags)) as brickd:
            connection = IPConnectionAsync(HOST, brickd.port, keepalive_idle=0.01)
            caplog.set_level(logging.INFO, LOGGER)  # The connection sets the level when it is created
            async with connection:
                packets = await brickd.wait_for_packets(3)
                assert connection.is_connected
            return packets[:3]

    probes = run(scenario())
    assert [(packet.uid, packet.function_id, packet.response_expected) for packet in probes] == [(1, PROBE, True)] * 3
    assert "TCP keepalive cannot be fully configured for host 127.0.0.1" in caplog.text


def test_a_host_without_a_socket_is_probed(monkeypatch: pytest.MonkeyPatch) -> None:
    """A transport, that does not expose its socket, cannot be configured."""
    get_extra_info = asyncio.StreamWriter.get_extra_info

    def without_socket(writer: asyncio.StreamWriter, name: str, default: Any = None) -> Any:
        return None if name == "socket" else get_extra_info(writer, name, default)

    monkeypatch.setattr(asyncio.StreamWriter, "get_extra_info", without_socket)

    async def scenario() -> Packet:
        async with FakeBrickd(brick_daemon()) as brickd:
            async with IPConnectionAsync(HOST, brickd.port, keepalive_idle=0.01):
                return (await brickd.wait_for_packets(1))[0]

    assert run(scenario()) == Packet(1, PROBE, 1, True)


def test_a_host_that_sends_data_is_not_probed(unsupported: None) -> None:
    """The callbacks show, that the host is alive. The host is only probed, once it is quiet."""
    del unsupported

    async def scenario() -> list[Packet]:
        async with FakeBrickd(brick_daemon()) as brickd:
            async with IPConnectionAsync(HOST, brickd.port, keepalive_idle=0.2):
                await brickd.wait_for_connections(1)
                for _ in range(20):
                    brickd.send(callback(12345, 4))
                    await asyncio.sleep(0.02)
                assert not brickd.received
                return await brickd.wait_for_packets(1)

    assert run(scenario())[0].function_id == PROBE


def test_a_dead_host_is_detected_by_the_probe(unsupported: None) -> None:
    """
    The host does not answer the probe within `keepalive_interval` * `keepalive_count`. The connection is lost, as if
    the host had closed it: The readers are told and the connection can be established again.
    """
    del unsupported

    async def scenario() -> list[Packet]:
        async with FakeBrickd() as brickd:  # It does not answer anything, like a host that is gone
            connection = IPConnectionAsync(
                HOST, brickd.port, keepalive_idle=0.05, keepalive_interval=0.01, keepalive_count=3
            )
            await connection.connect()
            enumerations = connection.read_enumeration()
            async with asyncio.timeout(2):
                with pytest.raises(
                    NotConnectedError,
                    match=f"^{re.escape(f'Tinkerforge IP Connection to {HOST}:{brickd.port} lost.')}$",
                ):
                    await anext(enumerations)
            assert not connection.is_connected
            await connection.connect()
            assert connection.is_connected
            await connection.disconnect()
            return brickd.received

    assert run(scenario())[0] == Packet(1, PROBE, 1, True)


def test_the_probe_stops_if_the_connection_is_closed(unsupported: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """The connection was lost, before the probe was sent. The probe leaves it to the main loop to clean up."""
    del unsupported

    async def scenario() -> tuple[list[Packet], bool]:
        async with FakeBrickd(brick_daemon()) as brickd:
            connection = IPConnectionAsync(HOST, brickd.port, keepalive_idle=0.05)
            await connection.connect()
            main_loop, probe = getattr(connection, "_IPConnectionAsync__running_tasks")
            if "probe" not in repr(probe):
                main_loop, probe = probe, main_loop
            with monkeypatch.context() as patch:
                # The transport is closing
                patch.setattr(IPConnectionAsync, "is_connected", property(lambda self: False))
                async with asyncio.timeout(1):
                    await probe
            await connection.disconnect()
            return brickd.received, main_loop.cancelled()

    assert run(scenario()) == ([], True)


def test_the_probe_is_cancelled_when_disconnecting(unsupported: None) -> None:
    """No task is left behind."""
    del unsupported

    async def scenario() -> list[asyncio.Task[None]]:
        async with FakeBrickd(brick_daemon()) as brickd:
            connection = IPConnectionAsync(HOST, brickd.port)
            await connection.connect()
            # The main loop and the probe
            tasks = list(getattr(connection, "_IPConnectionAsync__running_tasks"))
            await connection.disconnect()
            return tasks

    tasks = run(scenario())
    assert len(tasks) == 2
    assert all(task.cancelled() for task in tasks)


# ----------------------------------------------------------------------------------------------------------------------
# The operating system declares the connection dead
# ----------------------------------------------------------------------------------------------------------------------
def test_a_connection_timed_out_by_the_operating_system_is_lost(caplog: pytest.LogCaptureFixture) -> None:
    """
    TCP keepalive fails the socket with ETIMEDOUT. asyncio passes the error to the reader. The connection is lost, as if
    the host had closed it. This is not an unexpected error, that is logged.
    """

    async def scenario() -> None:
        async with FakeBrickd() as brickd:
            connection = IPConnectionAsync(HOST, brickd.port)
            await connection.connect()
            events = connection.read_events(12345)
            reader: asyncio.StreamReader = getattr(connection, "_IPConnectionAsync__reader")
            reader.set_exception(TimeoutError(errno.ETIMEDOUT, "Connection timed out"))
            async with asyncio.timeout(1):
                with pytest.raises(
                    NotConnectedError,
                    match=f"^{re.escape(f'Tinkerforge IP Connection to {HOST}:{brickd.port} lost.')}$",
                ):
                    await anext(events)
            await connection.disconnect()

    run(scenario())
    assert "Error reading packet" not in caplog.text
