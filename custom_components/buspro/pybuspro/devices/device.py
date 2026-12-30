import asyncio

from .control import _ReadStatusOfChannels


def startup_read_delay(device_address, base=0.0, window=15.0):
    """Return a base delay plus deterministic-per-process jitter.

    Every device requesting its initial state at the same fixed offset causes a
    thundering-herd burst of read telegrams at startup. Spreading each device
    across a window keeps the gateway from being hammered at one instant.
    """
    jitter = (abs(hash(str(device_address))) % int(window * 10)) / 10.0
    return base + jitter


# Seconds to wait after each startup status read before repeating it, used by
# read_until_answered() below. A module may not answer that one read (busy
# answering many channels at once, startup congestion, ...), which would
# otherwise leave a device without data until its next periodic poll; this
# was first found and fixed for FloorHeating (see CHANGELOG).
STARTUP_READ_RETRY_DELAYS = (5, 10, 20, 30, 60)


async def read_until_answered(send_read, is_answered, retry_delays=None):
    """Call ``send_read()``, then retry it after each delay in
    ``retry_delays`` (default ``STARTUP_READ_RETRY_DELAYS``) until
    ``is_answered()`` is true.

    ``send_read`` is a zero-argument coroutine function that sends one status
    read; ``is_answered`` is a zero-argument callable, true once a reply has
    updated the caller's state. Independent of ``Device`` so a coordinator
    that is not itself a device (``RelayModule``) can use it too.
    """
    if retry_delays is None:
        retry_delays = STARTUP_READ_RETRY_DELAYS
    for retry_delay in retry_delays:
        await send_read()
        await asyncio.sleep(retry_delay)
        if is_answered():
            return


class CommandNotConfirmed(Exception):
    """The device did not confirm a command within the configured retries."""


class Device(object):
    def __init__(self, buspro, device_address, name=""):
        # device_address = (subnet_id, device_id, ...)

        self._device_address = device_address
        self._buspro = buspro
        self._name = name
        self.device_updated_cbs = []
        # Hold strong references to fire-and-forget tasks. asyncio keeps only a
        # weak reference to a bare ensure_future/create_task result, so without
        # this the loop may garbage-collect the task before it completes and a
        # state update or init read is silently dropped.
        self._pending_tasks = set()
        # (timeout, retries) when commands wait for the device's response.
        self._confirmation = None
        self._confirmation_waiters = []
        self._confirmation_cb_registered = False
        # True once a status telegram has updated this device at least once;
        # a subclass's telegram callback sets this, and a startup read is
        # retried (see read_until_answered) until it does.
        self._status_received = False

    def _spawn(self, coro):
        task = asyncio.ensure_future(coro)
        self._pending_tasks.add(task)
        task.add_done_callback(self._pending_tasks.discard)
        return task

    @property
    def name(self):
        return self._name

    @property
    def device_address(self):
        return self._device_address

    def register_telegram_received_cb(self, telegram_received_cb, postfix=None):
        self._buspro.register_telegram_received_device_cb(telegram_received_cb, self._device_address, postfix)

    def unregister_telegram_received_cb(self, telegram_received_cb, postfix=None):
        self._buspro.unregister_telegram_received_device_cb(telegram_received_cb, self._device_address, postfix)

    def register_device_updated_cb(self, device_updated_cb):
        """Register device updated callback."""
        self.device_updated_cbs.append(device_updated_cb)

    def unregister_device_updated_cb(self, device_updated_cb):
        """Unregister device updated callback."""
        try:
            self.device_updated_cbs.remove(device_updated_cb)
        except ValueError:
            pass

    async def _device_updated(self):
        # One failing listener must not prevent the others from updating.
        for device_updated_cb in list(self.device_updated_cbs):
            try:
                await device_updated_cb(self)
            except Exception:
                self._buspro.logger.exception("Error in device_updated callback")

    async def _send_telegram(self, telegram):
        await self._buspro.network_interface.send_telegram(telegram)

    # async def _send_control(self, control):
    #     await self._buspro.network_interface.send_control(control)

    def _call_device_updated(self):
        self._spawn(self._device_updated())

    def _cancel_pending_tasks(self):
        for task in tuple(self._pending_tasks):
            if not task.done():
                task.cancel()

    def close(self):
        """Release loop tasks held by this device. Subclasses also detach bus
        callbacks."""
        self._cancel_pending_tasks()
        if self._confirmation_cb_registered:
            self._confirmation_cb_registered = False
            try:
                self.unregister_telegram_received_cb(self._confirmation_telegram_cb)
            except ValueError:
                pass

    def configure_confirmation(self, enabled=False, timeout=5.0, retries=3):
        """Make commands wait until the device confirms them.

        When enabled, a command whose response telegram does not arrive
        within ``timeout`` seconds is sent again, up to ``retries`` more
        times; then ``CommandNotConfirmed`` is raised. Disabled (the
        default), commands are sent once without waiting.
        """
        if not enabled:
            self._confirmation = None
            return
        self._confirmation = (max(0.1, float(timeout)), max(0, int(retries)))
        if not self._confirmation_cb_registered:
            self._confirmation_cb_registered = True
            self.register_telegram_received_cb(self._confirmation_telegram_cb)

    @property
    def confirmation_enabled(self):
        return self._confirmation is not None

    async def _send_confirmed(self, description, send, matches):
        """Run ``send``; with confirmation enabled, wait for a telegram from
        this device for which ``matches(telegram)`` is true, resending on
        timeout.

        The waiter is registered before sending so a fast reply is not lost.
        """
        if self._confirmation is None:
            await send()
            return
        timeout, retries = self._confirmation
        attempts = retries + 1
        for _attempt in range(attempts):
            waiter = (matches, asyncio.get_running_loop().create_future())
            self._confirmation_waiters.append(waiter)
            try:
                await send()
                await asyncio.wait_for(waiter[1], timeout)
                return
            except asyncio.TimeoutError:
                continue
            finally:
                self._confirmation_waiters.remove(waiter)
        raise CommandNotConfirmed(
            f"{self._name or self._device_address} did not confirm {description} "
            f"(sent {attempts} times, waited {timeout:g} s each)"
        )

    def _confirmation_telegram_cb(self, telegram):
        if not self._confirmation_waiters:
            return
        source = telegram.source_address
        if source is None or tuple(source)[:2] != tuple(self._device_address)[:2]:
            return
        for matches, future in tuple(self._confirmation_waiters):
            if not future.done() and matches(telegram):
                future.set_result(telegram)

    def _call_read_current_status_of_channels(self, run_from_init=False):

        async def send_read():
            read_status_of_channels = _ReadStatusOfChannels(self._buspro)
            read_status_of_channels.subnet_id, read_status_of_channels.device_id = self._device_address
            await read_status_of_channels.send()

        async def read_current_state_of_channels():
            if not run_from_init:
                await send_read()
                return
            await asyncio.sleep(startup_read_delay(self._device_address, base=3))
            await read_until_answered(send_read, lambda: self._status_received)

        self._spawn(read_current_state_of_channels())
