import mne

from Engine.Object.Signal.Frequency.PSDMultitaperSignal import PSDMultitaperSignal
from Engine.Object.Signal.Frequency.PSDWelchSignal import PSDWelchSignal
from Engine.Object.Signal.Signal import Signal
from Engine.Object.Signal.SignalTypeEnum import SignalTypeEnum
from Engine.Object.Signal.Time.TimeSignal import TimeSignal
from Engine.Object.Signal.TimeFrequency.DWTSignal import DWTSignal
from Engine.Object.Signal.TimeFrequency.SpectrogramSignal import SpectrogramSignal


def signal_by_type(signal_type: SignalTypeEnum, mne_object: mne.io.BaseRaw) -> Signal:
    """
    Signal object of the representation, wrapping the EDF recording.
    """
    match signal_type:
        case SignalTypeEnum.Time:
            return TimeSignal(mne_object)

        case SignalTypeEnum.PSDWelch:
            return PSDWelchSignal(mne_object)

        case SignalTypeEnum.PSDMultitaper:
            return PSDMultitaperSignal(mne_object)

        case SignalTypeEnum.Spectrogram:
            return SpectrogramSignal(mne_object)

        case SignalTypeEnum.DWT:
            return DWTSignal(mne_object)

        case _:
            return Signal(mne_object)
