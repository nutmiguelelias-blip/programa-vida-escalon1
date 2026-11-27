"""Reproductor nativo adaptativo FLOW V.I.D.A. para Windows y macOS (GUI + CLI)."""
import argparse
import atexit
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from adaptador_universal import convertir_codec
from motor_adaptativo import (
    PERFILES_DISPONIBLES,
    abrir_y_adaptar,
    cargar_perfiles_audifonos,
    detectar_hardware_audio,
)


class ControladorAudio:
    """Reproduce WAV en tiempo real usando CoreAudio (macOS afplay) o Windows (ffplay / winsound)."""

    def __init__(self):
        self.proceso = None
        self.temp_wav = None
        self.reproduciendo = False
        atexit.register(self.detener)

    def _limpiar_temp(self):
        if self.temp_wav is not None:
            try:
                Path(self.temp_wav).unlink(missing_ok=True)
            except OSError:
                pass
            self.temp_wav = None

    def detener(self):
        self.reproduciendo = False
        if self.proceso is not None:
            try:
                if self.proceso.poll() is None:
                    self.proceso.terminate()
                    self.proceso.wait(timeout=1.5)
            except Exception:
                try:
                    self.proceso.kill()
                except Exception:
                    pass
            self.proceso = None
        if sys.platform == "win32":
            try:
                import winsound
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass
        self._limpiar_temp()

    def reproducir_wav(self, wav_bytes: bytes, volumen_pct: int = 85, on_finish=None):
        self.detener()
        tf = tempfile.NamedTemporaryFile(prefix="flow_play_", suffix=".wav", delete=False)
        tf.write(wav_bytes)
        tf.close()
        self.temp_wav = tf.name
        self.reproduciendo = True
        vol_pct = max(0, min(100, int(volumen_pct)))

        if sys.platform == "darwin":
            cmd = ["afplay", "-v", f"{vol_pct / 100.0:.3f}", self.temp_wav]
            self.proceso = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif sys.platform == "win32" and shutil.which("ffplay"):
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            cmd = [
                "ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
                "-volume", str(vol_pct), self.temp_wav,
            ]
            self.proceso = subprocess.Popen(
                cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags
            )
        elif sys.platform == "win32":
            import winsound
            winsound.PlaySound(self.temp_wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return "winsound"
        elif shutil.which("ffplay"):
            cmd = [
                "ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
                "-volume", str(vol_pct), self.temp_wav,
            ]
            self.proceso = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            raise RuntimeError("No se encontró afplay (macOS) ni ffplay/winsound para reproducir audio")

        proc = self.proceso

        def _vigilar():
            proc.wait()
            if self.proceso is proc:
                self.reproduciendo = False
                self._limpiar_temp()
                if on_finish is not None:
                    on_finish()

        threading.Thread(target=_vigilar, daemon=True).start()
        return cmd[0]

    def esperar_cli(self):
        try:
            while self.reproduciendo:
                if self.proceso is not None and self.proceso.poll() is not None:
                    break
                time.sleep(0.25)
        except KeyboardInterrupt:
            pass
        finally:
            self.detener()


def _limpiar_para_json(res):
    copia = {k: v for k, v in res.items() if k != "wav_salida"}
    return copia


def lanzar_gui(archivo_inicial: Path | None = None, perfil_inicial: str = "auto",
               auricular_inicial: str | None = None, ganancia_inicial: float = 0.0):
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("FLOW V.I.D.A. — Reproductor Nativo Adaptativo")
    root.geometry("760x640")
    root.minsize(680, 580)
    root.configure(bg="#0f172a")

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("TCombobox", fieldbackground="#1e293b", background="#334155", foreground="#f8fafc")

    player = ControladorAudio()
    curvas = cargar_perfiles_audifonos()
    lista_auriculares = ["ninguno"] + sorted(curvas.get("perfiles", {}).keys())

    estado = {
        "archivo": Path(archivo_inicial) if archivo_inicial else None,
        "hw": detectar_hardware_audio(),
        "resultado": None,
    }

    var_archivo = tk.StringVar(value=str(estado["archivo"]) if estado["archivo"] else "Ningún archivo cargado (.flow, .wav, .flac, .m4a, .mp3)")
    var_badge = tk.StringVar(value="Listo para abrir un archivo .flow o códec compatible")
    var_hw = tk.StringVar()
    var_hw_detalle = tk.StringVar()
    var_perfil = tk.StringVar(value=perfil_inicial)
    var_auricular = tk.StringVar(value=auricular_inicial or "ninguno")
    var_ganancia = tk.DoubleVar(value=ganancia_inicial)
    var_volumen = tk.IntVar(value=88)
    var_telemetria = tk.StringVar(value="Esperando audio...")

    def refrescar_hw():
        hw = detectar_hardware_audio()
        estado["hw"] = hw
        act = hw["dispositivo_activo"]
        var_hw.set(f"{hw['so']} · Salida activa: {act['nombre']} ({act['canales']} ch, {act['hz_max']} Hz)")
        otros = " | ".join(d["nombre"] for d in hw["dispositivos"])
        var_hw_detalle.set(
            f"Auto-perfil recomendado: {hw['perfil_recomendado'].upper()} — {hw['motivo_recomendacion']}\n"
            f"Salidas detectadas: {otros}"
        )

    def procesar_y_opcionalmente_tocar(tocar: bool = False):
        ruta = estado["archivo"]
        if not ruta or not ruta.is_file():
            return
        var_badge.set("Decodificando, verificando SHA-256 y adaptando al hardware...")

        def _worker():
            try:
                res = abrir_y_adaptar(
                    ruta,
                    perfil=var_perfil.get(),
                    auricular=var_auricular.get(),
                    ganancia_db=float(var_ganancia.get()),
                    dispositivo_info=estado["hw"],
                )
            except Exception as exc:
                root.after(0, lambda: (
                    var_badge.set(f"Error: {exc}"),
                    messagebox.showerror("FLOW V.I.D.A.", str(exc)),
                ))
                return

            def _ui_ok():
                estado["resultado"] = res
                org = res["origen"]
                modo_tx = "BIT-EXACT (0 DSP)" if res["bit_exact_bypass"] else f"Adaptado ({res['perfil_aplicado']})"
                var_badge.set(
                    f"SHA-256 VERIFICADO · 0 errores · {org['codec_origen']} · {modo_tx}"
                )
                aur_txt = res["auricular_aplicado"] or "Sin compensación de audífonos"
                var_telemetria.set(
                    f"Geometría: {org['hz']} Hz · {org['bits']} bits · {org['canales']} ch · {org['duracion_s']:.2f} s\n"
                    f"Perfil aplicado: {res['perfil_aplicado']} | Auricular: {aur_txt} | Ganancia total: {res['ganancia_aplicada_db']:+.2f} dB\n"
                    f"Nivel RMS: {res['rms_antes_db']:.2f} dB → {res['rms_despues_db']:.2f} dB | Pico: {res['pico_antes_db']:.2f} → {res['pico_despues_db']:.2f} dBFS\n"
                    f"PCM SHA-256: {org['huellas']['pcm_sha256'][:24]}... | Huella C-4: {org['huellas']['vida_c4_sha256'][:24]}..."
                )
                if tocar:
                    reproducir_actual()

            root.after(0, _ui_ok)

        threading.Thread(target=_worker, daemon=True).start()

    def reproducir_actual():
        res = estado["resultado"]
        if res is None:
            if estado["archivo"]:
                procesar_y_opcionalmente_tocar(tocar=True)
            else:
                elegir_archivo()
            return
        try:
            backend = player.reproducir_wav(
                res["wav_salida"],
                volumen_pct=var_volumen.get(),
                on_finish=lambda: root.after(0, lambda: var_badge.set("Reproducción finalizada · SHA-256 verificado")),
            )
            var_badge.set(f"Reproduciendo ({backend}) · Perfil {res['perfil_aplicado']} · Pico {res['pico_despues_db']:.2f} dBFS")
        except Exception as exc:
            messagebox.showerror("Error de reproducción", str(exc))

    def elegir_archivo():
        p = filedialog.askopenfilename(
            title="Abrir archivo .flow o música compatible",
            filetypes=[
                ("Audio FLOW y códecs", "*.flow *.wav *.flac *.m4a *.mp3 *.ogg *.opus *.aiff"),
                ("Archivos FLOW", "*.flow"),
                ("Todos los archivos", "*.*"),
            ],
        )
        if p:
            estado["archivo"] = Path(p)
            var_archivo.set(p)
            procesar_y_opcionalmente_tocar(tocar=True)

    def convertir_otro_codec():
        if not estado["archivo"] or not estado["archivo"].is_file():
            messagebox.showinfo("FLOW V.I.D.A.", "Primero abre un archivo .flow o de audio.")
            return
        p = filedialog.asksaveasfilename(
            title="Convertir universalmente a otro códec",
            initialfile=estado["archivo"].stem,
            defaultextension=".flac",
            filetypes=[
                ("FLOW sin pérdida (.flow)", "*.flow"),
                ("FLAC sin pérdida (.flac)", "*.flac"),
                ("Apple Lossless ALAC (.m4a)", "*.m4a"),
                ("WAV PCM exacto (.wav)", "*.wav"),
                ("AIFF PCM exacto (.aiff)", "*.aiff"),
                ("MP3 320 kbps (.mp3)", "*.mp3"),
                ("Opus (.opus)", "*.opus"),
            ],
        )
        if not p:
            return
        var_badge.set(f"Convirtiendo con verificador C-4 hacia {Path(p).name}...")

        def _conv():
            try:
                cert = convertir_codec(estado["archivo"], Path(p))
                msg = (
                    f"Conversión completada: {Path(p).name}\n"
                    f"Tamaño: {cert['bytes_salida']:,} B\n"
                    f"PCM sin pérdida verificado (SHA-256 + C-4): {'SÍ (0 errores)' if cert['pcm_exacto_verificado'] else 'No (códec con pérdida)'}"
                )
                root.after(0, lambda: (
                    var_badge.set(f"Convertido OK: {Path(p).name}"),
                    messagebox.showinfo("Adaptador Universal FLOW", msg),
                ))
            except Exception as exc:
                root.after(0, lambda: (
                    var_badge.set(f"Error al convertir: {exc}"),
                    messagebox.showerror("Error al convertir", str(exc)),
                ))

        threading.Thread(target=_conv, daemon=True).start()

    def exportar_wav_adaptado():
        res = estado["resultado"]
        if res is None:
            messagebox.showinfo("FLOW V.I.D.A.", "Primero abre un archivo para exportar su WAV adaptado.")
            return
        p = filedialog.asksaveasfilename(
            title="Guardar WAV adaptado al perfil activo",
            initialfile=f"{estado['archivo'].stem}_{res['perfil_aplicado']}.wav",
            defaultextension=".wav",
            filetypes=[("WAV PCM", "*.wav")],
        )
        if p:
            Path(p).write_bytes(res["wav_salida"])
            messagebox.showinfo("Exportado", f"WAV guardado en:\n{p}")

    # Encabezado
    hdr = tk.Frame(root, bg="#0f172a", padx=18, pady=12)
    hdr.pack(fill="x")
    tk.Label(hdr, text="FLOW V.I.D.A. · Reproductor Nativo Adaptativo", font=("Segoe UI", 16, "bold"), fg="#f8fafc", bg="#0f172a").pack(anchor="w")
    tk.Label(hdr, textvariable=var_badge, font=("Segoe UI", 10, "bold"), fg="#34d399", bg="#0f172a").pack(anchor="w", pady=(4, 0))

    # Tarjeta Hardware
    card_hw = tk.Frame(root, bg="#1e293b", padx=14, pady=10, highlightbackground="#334155", highlightthickness=1)
    card_hw.pack(fill="x", padx=18, pady=6)
    row_hw = tk.Frame(card_hw, bg="#1e293b")
    row_hw.pack(fill="x")
    tk.Label(row_hw, textvariable=var_hw, font=("Segoe UI", 10, "bold"), fg="#38bdf8", bg="#1e293b").pack(side="left")
    tk.Button(row_hw, text="Re-detectar", command=lambda: (refrescar_hw(), procesar_y_opcionalmente_tocar(False)),
              bg="#334155", fg="#f8fafc", relief="flat", padx=10, pady=2).pack(side="right")
    tk.Label(card_hw, textvariable=var_hw_detalle, font=("Segoe UI", 9), fg="#cbd5e1", bg="#1e293b", justify="left", wraplength=700).pack(anchor="w", pady=(6, 0))

    # Tarjeta Archivo + Controles
    card_ctl = tk.Frame(root, bg="#1e293b", padx=14, pady=12, highlightbackground="#334155", highlightthickness=1)
    card_ctl.pack(fill="x", padx=18, pady=6)
    tk.Label(card_ctl, textvariable=var_archivo, font=("Consolas", 9), fg="#e2e8f0", bg="#1e293b", anchor="w", wraplength=700).pack(fill="x", pady=(0, 8))

    grid = tk.Frame(card_ctl, bg="#1e293b")
    grid.pack(fill="x")
    tk.Label(grid, text="Perfil de bocina / salida:", font=("Segoe UI", 9, "bold"), fg="#cbd5e1", bg="#1e293b").grid(row=0, column=0, sticky="w", pady=4)
    cb_perf = ttk.Combobox(grid, textvariable=var_perfil, values=list(PERFILES_DISPONIBLES.keys()), state="readonly", width=26)
    cb_perf.grid(row=0, column=1, sticky="w", padx=(8, 16), pady=4)
    cb_perf.bind("<<ComboboxSelected>>", lambda _e: procesar_y_opcionalmente_tocar(player.reproduciendo))

    tk.Label(grid, text="Audífono AutoEq (opcional):", font=("Segoe UI", 9, "bold"), fg="#cbd5e1", bg="#1e293b").grid(row=1, column=0, sticky="w", pady=4)
    cb_aur = ttk.Combobox(grid, textvariable=var_auricular, values=lista_auriculares, state="readonly", width=26)
    cb_aur.grid(row=1, column=1, sticky="w", padx=(8, 16), pady=4)
    cb_aur.bind("<<ComboboxSelected>>", lambda _e: procesar_y_opcionalmente_tocar(player.reproduciendo))

    tk.Label(grid, text="Ganancia DSP (dB):", font=("Segoe UI", 9, "bold"), fg="#cbd5e1", bg="#1e293b").grid(row=0, column=2, sticky="w", pady=4)
    tk.Scale(grid, from_=-12.0, to=6.0, resolution=0.5, orient="horizontal", variable=var_ganancia,
             bg="#1e293b", fg="#f8fafc", highlightthickness=0, troughcolor="#0f172a", length=180).grid(row=0, column=3, padx=6)

    tk.Label(grid, text="Volumen (%):", font=("Segoe UI", 9, "bold"), fg="#cbd5e1", bg="#1e293b").grid(row=1, column=2, sticky="w", pady=4)
    tk.Scale(grid, from_=0, to=100, resolution=2, orient="horizontal", variable=var_volumen,
             bg="#1e293b", fg="#f8fafc", highlightthickness=0, troughcolor="#0f172a", length=180).grid(row=1, column=3, padx=6)

    # Botonera principal
    btns = tk.Frame(root, bg="#0f172a", padx=18, pady=8)
    btns.pack(fill="x")
    for texto, cmd, bg in [
        ("Abrir .flow / audio", elegir_archivo, "#334155"),
        ("Reproducir", reproducir_actual, "#0284c7"),
        ("Reaplicar DSP", lambda: procesar_y_opcionalmente_tocar(player.reproduciendo), "#2563eb"),
        ("Detener", lambda: (player.detener(), var_badge.set("Detenido")), "#dc2626"),
        ("Convertir códec...", convertir_otro_codec, "#059669"),
        ("Exportar WAV", exportar_wav_adaptado, "#475569"),
    ]:
        tk.Button(btns, text=texto, command=cmd, bg=bg, fg="#ffffff", font=("Segoe UI", 9, "bold"),
                  relief="flat", padx=10, pady=7).pack(side="left", padx=(0, 8))

    # Tarjeta Telemetría
    card_tel = tk.Frame(root, bg="#1e293b", padx=14, pady=12, highlightbackground="#334155", highlightthickness=1)
    card_tel.pack(fill="both", expand=True, padx=18, pady=(4, 16))
    tk.Label(card_tel, text="Verificación criptográfica y telemetría acústica", font=("Segoe UI", 9, "bold"), fg="#94a3b8", bg="#1e293b").pack(anchor="w")
    tk.Label(card_tel, textvariable=var_telemetria, font=("Consolas", 9), fg="#f1f5f9", bg="#1e293b", justify="left", wraplength=700).pack(anchor="w", pady=(8, 0))

    def al_cerrar():
        player.detener()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", al_cerrar)
    refrescar_hw()
    if estado["archivo"] and estado["archivo"].is_file():
        root.after(120, lambda: procesar_y_opcionalmente_tocar(tocar=True))
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", nargs="?", type=Path, help="Archivo .flow, .wav, .flac, .m4a, .mp3, etc.")
    parser.add_argument("--detectar", action="store_true", help="Muestra el hardware de audio detectado en JSON")
    parser.add_argument("--info", action="store_true", help="Decodifica, adapta en memoria y muestra telemetría JSON")
    parser.add_argument("--cli", action="store_true", help="Reproduce directamente en terminal sin ventana GUI")
    parser.add_argument("--perfil", default="auto", choices=list(PERFILES_DISPONIBLES))
    parser.add_argument("--auricular", help="Modelo AutoEq de perfiles_audifonos.json")
    parser.add_argument("--ganancia", type=float, default=0.0)
    parser.add_argument("--volumen", type=int, default=88)
    parser.add_argument("--exportar", type=Path, help="Exporta el WAV adaptado sin reproducir")
    parser.add_argument("--convertir", type=Path, help="Convierte usando el adaptador universal y sale")
    args = parser.parse_args()

    if args.detectar:
        print(json.dumps(detectar_hardware_audio(), ensure_ascii=False, indent=2))
        return 0

    if args.convertir:
        if not args.archivo:
            parser.error("--convertir requiere un archivo de entrada")
        cert = convertir_codec(args.archivo, args.convertir)
        print(json.dumps(cert, ensure_ascii=False, indent=2))
        return 0

    if args.exportar:
        if not args.archivo:
            parser.error("--exportar requiere un archivo de entrada")
        res = abrir_y_adaptar(args.archivo, perfil=args.perfil, auricular=args.auricular, ganancia_db=args.ganancia)
        args.exportar.parent.mkdir(parents=True, exist_ok=True)
        args.exportar.write_bytes(res["wav_salida"])
        print(json.dumps(_limpiar_para_json(res), ensure_ascii=False, indent=2))
        return 0

    if args.info:
        if not args.archivo:
            parser.error("--info requiere un archivo de entrada")
        res = abrir_y_adaptar(args.archivo, perfil=args.perfil, auricular=args.auricular, ganancia_db=args.ganancia)
        print(json.dumps(_limpiar_para_json(res), ensure_ascii=False, indent=2))
        return 0

    if args.cli:
        if not args.archivo:
            parser.error("--cli requiere un archivo de entrada")
        res = abrir_y_adaptar(args.archivo, perfil=args.perfil, auricular=args.auricular, ganancia_db=args.ganancia)
        print(json.dumps(_limpiar_para_json(res), ensure_ascii=False, indent=2), flush=True)
        player = ControladorAudio()
        player.reproducir_wav(res["wav_salida"], volumen_pct=args.volumen)
        player.esperar_cli()
        return 0

    lanzar_gui(args.archivo, args.perfil, args.auricular, args.ganancia)
    return 0


if __name__ == "__main__":
    sys.exit(main())
