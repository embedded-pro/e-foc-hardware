#!/usr/bin/env python3
"""Download Infineon's PSpice library of 80 V OptiMOS FETs and keep the bridge FET's model (S2, S4).

models/infineon/ is not in git: Infineon gives no permission to redistribute. Run this once per clone.
"""
import io
import pathlib
import urllib.request
import zipfile

TARGET = pathlib.Path(__file__).resolve().parent / "models" / "infineon" / "bsz084n08ns5.lib"
URL = ("https://www.infineon.com/dgdl/Infineon-SimulationModel_OptiMOS_PowerMOSFET_PSpice_80V_N-Channel-SM-v01_00-EN.zip")
MEMBER = "OptiMOS5/OptiMOS5_80V_Cadence_PSpice.lib"


def main():
    request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (fetch_models.py)"})
    archive = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(request, timeout=120).read()))
    text = archive.read(MEMBER).decode("latin-1")
    blocks = []
    for name in ("S5_80_e_var", "BSZ084N08NS5_L1"):
        start = text.index(f".SUBCKT {name} ")
        blocks.append(text[start:text.index(".ENDS", start) + 5])
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text("* From Infineon's OptiMOS5 80V PSpice library\n" + "\n\n".join(blocks) + "\n", encoding="utf-8")
    print(TARGET)


if __name__ == "__main__":
    main()
