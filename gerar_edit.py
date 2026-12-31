"""Gera um edit vertical com cortes ao ritmo da música.

Precisas de: FFmpeg instalado e  pip install librosa
Pastas:      clips/  (vídeos)  e  musica.mp3  ao lado deste ficheiro
Usar:        python gerar_edit.py
"""
import random
import subprocess
import tempfile
from pathlib import Path

import librosa

PASTA_CLIPS = Path("clips")
MUSICA = "musica.mp3"
SAIDA = "edit.mp4"
DURACAO = 20          # segundos do edit
BATIDAS_POR_CORTE = 2  # 1 = cortes muito rápidos, 4 = lentos
FPS = 30


def correr(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], check=True)


def duracao(ficheiro):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(ficheiro)],
        capture_output=True, text=True, check=True)
    return float(r.stdout)


def tempos_de_corte():
    som, sr = librosa.load(MUSICA, duration=DURACAO)
    _, batidas = librosa.beat.beat_track(y=som, sr=sr, units="time")
    fim = min(DURACAO, len(som) / sr)
    meio = [float(t) for t in batidas[::BATIDAS_POR_CORTE] if 0.3 < t < fim - 0.3]
    if not meio:  # sem batidas detetadas: corta de 1 em 1 segundo
        meio = [float(t) for t in range(1, int(fim))]
    return [0.0, *meio, fim]


def main():
    clips = [p for p in PASTA_CLIPS.glob("*")
             if p.suffix.lower() in {".mp4", ".mkv", ".mov", ".webm"}]
    if not clips:
        raise SystemExit("Mete vídeos na pasta clips/")

    tempos = tempos_de_corte()
    with tempfile.TemporaryDirectory() as tmp:
        partes, fila = [], []
        for i, (a, b) in enumerate(zip(tempos, tempos[1:])):
            if not fila:
                fila = random.sample(clips, len(clips))
            clip = fila.pop()
            # contar em frames evita que os cortes se desalinhem da música
            frames = round(b * FPS) - round(a * FPS)
            inicio = random.uniform(0, max(0, duracao(clip) - (b - a) - 0.1))
            zoom = 1.12 if i % 2 else 1.0  # alterna um "punch in"
            w, h = int(1080 * zoom) // 2 * 2, int(1920 * zoom) // 2 * 2
            filtro = (f"scale={w}:{h}:force_original_aspect_ratio=increase,"
                      f"crop=1080:1920,setsar=1,fps={FPS},"
                      "eq=contrast=1.1:saturation=1.25")
            parte = Path(tmp) / f"{i:03}.mp4"
            # -stream_loop repete clips demasiado curtos
            correr("-stream_loop", "-1", "-ss", inicio, "-i", clip, "-an",
                   "-vf", filtro, "-frames:v", frames,
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", parte)
            partes.append(parte)

        lista = Path(tmp) / "lista.txt"
        lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in partes))
        correr("-f", "concat", "-safe", "0", "-i", lista, "-i", MUSICA,
               "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
               "-t", tempos[-1], SAIDA)
    print(f"Feito: {SAIDA} ({len(partes)} cortes)")


if __name__ == "__main__":
    main()
