"""Explicit editor helper, external official Rhubarb binary must already be installed by user."""
import argparse, json, os, pathlib, subprocess, tempfile
p=argparse.ArgumentParser()
p.add_argument("rhubarb",type=pathlib.Path)
p.add_argument("voice",type=pathlib.Path)
p.add_argument("output",type=pathlib.Path)
p.add_argument("--english",action="store_true")
a=p.parse_args()
if not a.rhubarb.is_file() or not a.voice.is_file() or a.output.exists():p.error("Explicit existing recognizer/audio and new output required")
# Outside game process. No shell, no external download, no environment probing.
with tempfile.TemporaryDirectory() as tmp:
 raw=pathlib.Path(tmp)/"raw.json"
 subprocess.run([str(a.rhubarb.resolve()),"-r","pocketSphinx" if a.english else "phonetic","-f","json","-o",str(raw),str(a.voice.resolve())],check=True,timeout=600)
 value=json.loads(raw.read_text())
 mapping={"A":1,"B":12,"C":11,"D":10,"E":13,"F":14,"G":2,"H":8,"X":0}
 rows=[];end=0.
 for cue in value["mouthCues"]:
  start,stop=float(cue["start"]),float(cue["end"])
  if not 0<=start<stop or start<end:raise ValueError("Invalid cue timeline")
  rows.append([start,stop,mapping[cue["value"]],.55]);end=stop
 with a.output.open("x") as f:json.dump({"cues":rows,"recognizer":"Rhubarb (editor offline; approximate visemes)"},f,indent=2)
