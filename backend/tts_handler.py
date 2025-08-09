from transformers import pipeline
import uuid, os
import numpy as np
import soundfile as sf

class TTSHandler:
    def __init__(self, model_id="facebook/mms-tts-eng", out_dir="./backend/static/audios"):
        self.tts = pipeline("text-to-speech", model=model_id)
        self.out_dir = out_dir
        os.makedirs(out_dir, exist_ok=True)

    def synthesize(self, text):
        out = self.tts(text)
        audio = out.get("audio")
        sr = int(out.get("sampling_rate", 22050))

        file_id = f"{uuid.uuid4()}.wav"
        file_path = os.path.join(self.out_dir, file_id)

        # Case 1: bytes WAV
        if isinstance(audio, (bytes, bytearray)):
            with open(file_path, "wb") as f:
                f.write(audio)
            return file_id

        # Case 2: array/tensor -> write proper WAV
        try:
            import torch
            if hasattr(torch, "Tensor") and isinstance(audio, torch.Tensor):
                audio = audio.detach().cpu().numpy()
        except Exception:
            pass

        audio = np.squeeze(np.array(audio))
        sf.write(file_path, audio, sr, subtype="PCM_16")
        return file_id
