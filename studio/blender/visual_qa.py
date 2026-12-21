"""Frame-sequence technical QA; warnings are not an artistic quality score."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from typing import Any
from PIL import Image, ImageChops, ImageStat

def inspect_sequence(frames_dir:str|Path,expected_width:int|None=None,expected_height:int|None=None,
                     max_luma_jump:float=32.0,duplicate_threshold:float=0.15)->dict[str,Any]:
    root=Path(frames_dir)
    files=sorted(root.glob("frame_*.png"),key=lambda p:int(''.join(c for c in p.stem if c.isdigit()) or 0))
    if not files: raise ValueError(f"No frame_*.png files found in {root}")
    issues=[]; metrics=[]; previous=None; dimensions=None
    for path in files:
        try:
            with Image.open(path) as image: image.load(); frame=image.convert("RGB")
        except Exception as exc:
            issues.append({"frame":path.name,"issue":"unreadable_image","detail":str(exc)}); continue
        if dimensions is None: dimensions=frame.size
        if frame.size!=dimensions: issues.append({"frame":path.name,"issue":"dimension_mismatch","dimensions":frame.size})
        if expected_width and frame.width!=expected_width: issues.append({"frame":path.name,"issue":"unexpected_width","actual":frame.width})
        if expected_height and frame.height!=expected_height: issues.append({"frame":path.name,"issue":"unexpected_height","actual":frame.height})
        gray=frame.resize((64,64)).convert("L"); luma=ImageStat.Stat(gray).mean[0]; extrema=gray.getextrema()
        pixels=gray.tobytes(); dark=sum(v<=3 for v in pixels)/(64*64); bright=sum(v>=252 for v in pixels)/(64*64)
        diff=None
        if previous is not None:
            diff=ImageStat.Stat(ImageChops.difference(gray,previous)).mean[0]
            if diff<duplicate_threshold: issues.append({"frame":path.name,"issue":"near_duplicate_frame","mean_difference":round(diff,4)})
            if abs(luma-metrics[-1]["mean_luma"])>max_luma_jump:
                issues.append({"frame":path.name,"issue":"large_luminance_jump","delta":round(luma-metrics[-1]["mean_luma"],2)})
        previous=gray.copy()
        metrics.append({"frame":path.name,"mean_luma":round(luma,3),"dark_fraction":round(dark,4),
                        "bright_fraction":round(bright,4),"sample_extrema":extrema,
                        "mean_frame_difference":None if diff is None else round(diff,4)})
    report={"schema_version":"1.0","status":"technical_review_required","frame_count":len(files),
            "valid_frame_count":len(metrics),"dimensions":dimensions,
            "portrait":bool(dimensions and dimensions[1]>dimensions[0]),"issues":issues,"frames":metrics,
            "notice":"Automated metrics cannot certify composition, animation quality, scientific clarity, or publishability."}
    if len(metrics)!=len(files): report["status"]="failed"
    if not report["portrait"]: issues.append({"issue":"not_portrait"})
    if issues and report["status"]!="failed": report["status"]="warnings_review_required"
    return report

def main()->int:
    parser=argparse.ArgumentParser(); parser.add_argument("--frames-dir",required=True); parser.add_argument("--output",required=True)
    parser.add_argument("--width",type=int); parser.add_argument("--height",type=int); args=parser.parse_args()
    report=inspect_sequence(args.frames_dir,args.width,args.height)
    Path(args.output).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"VISUAL_QA status={report['status']} frames={report['valid_frame_count']}/{report['frame_count']} issues={len(report['issues'])}")
    return 1 if report["status"]=="failed" else 0
if __name__=="__main__": raise SystemExit(main())
