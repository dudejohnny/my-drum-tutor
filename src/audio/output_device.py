import sys
import time
from contextlib import suppress

import sounddevice

from src.audio.model import FillRequest, OutputDevice, OutputPort
from src.outcome import Outcome

HOST_APIS = {"darwin": "Core Audio", "win32": "Windows WASAPI"}
AUDIO_ERRORS = (sounddevice.PortAudioError, ValueError, OSError)
NO_OUTPUT = "No audio output was found. Connect one, or choose another in Settings."


def host_api():
    wanted = HOST_APIS.get(sys.platform)
    apis = sounddevice.query_hostapis()
    return next((api for api in apis if api["name"] == wanted), apis[0])


def list_outputs():
    devices = sounddevice.query_devices()
    return [
        OutputDevice(devices[i]["name"], i, int(devices[i]["default_samplerate"]))
        for i in host_api()["devices"]
        if devices[i]["max_output_channels"] >= 2
    ]


def refresh_outputs():
    sounddevice._terminate()
    sounddevice._initialize()


def chosen_device(output_request):
    outputs = list_outputs()
    default = host_api()["default_output_device"]
    named = next((o for o in outputs if o.name == output_request.device), None)
    return named or next((o for o in outputs if o.index == default), None)


def open_output(output_request, fill):
    try:
        refresh_outputs()
        device = chosen_device(output_request)
        if device is None:
            return Outcome(None, NO_OUTPUT)
        settings = None
        if sys.platform == "win32":
            settings = sounddevice.WasapiSettings(auto_convert=True)
        now = time.perf_counter

        def callback(outdata, frames, time_info, status):
            delay = time_info.outputBufferDacTime - time_info.currentTime
            delay = delay if 0 < delay < 1 else stream.latency
            outdata[:] = fill(FillRequest(frames, now() + delay))

        stream = sounddevice.OutputStream(
            samplerate=device.rate,
            device=device.index,
            channels=2,
            dtype="float32",
            latency="low",
            blocksize=128 if sys.platform == "darwin" else 0,
            callback=callback,
            extra_settings=settings,
        )
        stream.start()
    except AUDIO_ERRORS:
        return Outcome(None, NO_OUTPUT)

    def close():
        with suppress(*AUDIO_ERRORS):
            stream.abort()
            stream.close()

    return Outcome(OutputPort(device.rate, now, close))
