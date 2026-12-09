import socket
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

UDP_PORT = 4210

# Az 1. potméter mindig a Windows fő hangerő (Master)
CHANNELS = {
    1: ["chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe"],
    2: ["discord.exe"],
    3: ["spotify.exe", "vlc.exe"]  
}

devices = AudioUtilities.GetSpeakers()
if hasattr(devices, "EndpointVolume"):
    master_volume = devices.EndpointVolume
elif hasattr(devices, "_dev"):
    interface = devices._dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    master_volume = cast(interface, POINTER(IAudioEndpointVolume))
else:
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    master_volume = cast(interface, POINTER(IAudioEndpointVolume))

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("0.0.0.0", UDP_PORT))

print(f"Hangkeverő figyel a {UDP_PORT}-es UDP porton... (Kilépés: Ctrl+C)")

last_vals = [-1, -1, -1, -1]

while True:
    data, addr = sock.recvfrom(1024)
    try:
        vals = [int(x) for x in data.decode("utf-8").strip().split(",")]
        if len(vals) != 4:
            continue

        # 1. potméter : Fő hangerő (Master)
        if vals[0] != last_vals[0]:
            master_volume.SetMasterVolumeLevelScalar(vals[0] / 100.0, None)

        # 2-4. potméter : Egyebek, amit csak szeretnék
        if vals[1:] != last_vals[1:]:
            sessions = AudioUtilities.GetAllSessions()
            for session in sessions:
                if not session.Process:
                    continue
                proc_name = session.Process.name().lower()
                for ch_idx, app_list in CHANNELS.items():
                    if proc_name in app_list and vals[ch_idx] != last_vals[ch_idx]:
                        session.SimpleAudioVolume.SetMasterVolume(vals[ch_idx] / 100.0, None)

        if vals != last_vals:
            print(f"MST: {vals[0]:3d}% | WEB: {vals[1]:3d}% | DSC: {vals[2]:3d}% | APP: {vals[3]:3d}%", end="\r")
            last_vals = vals

    except Exception as e:
        print(f"\nHiba: {e}")