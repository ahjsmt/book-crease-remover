# -*- coding: utf-8 -*-
"""
跨页扫描件 / 翻拍件的中缝暗带诊断与确定性亮度校正。

两类用途：
  1) diagnose  : 只扫描目录，输出每页的中缝暗度、亮部占比和页型分类，不改动图片。
  2) flatten   : 对指定图片做 LAB 亮度场拉平（只调亮度，不重绘角色/文字/配色），
                 适合浅底/留纸边跨页；满版深插画页效果有限，结论以 diagnose 为准。

依赖：opencv-python-headless, numpy, pillow
    pip install -r requirements.txt

用法示例：
  python book_crease_tools.py diagnose  <图片目录>
  python book_crease_tools.py flatten   <输入图> <输出图> [--compare 对照图]
  python book_crease_tools.py flatten-dir <输入目录> <输出目录> [--compare-dir 对照目录]
"""
import argparse
import os
import glob
import cv2
import numpy as np


# ---------- 诊断 ----------

def analyze(path: str) -> dict:
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    h, w = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    c = w // 2
    mid = L[:, c - 10:c + 10].mean()
    edge = np.concatenate([L[:, :15], L[:, w - 15:]]).mean()
    paper = (L > 180).mean() * 100
    gap = edge - mid
    if paper < 55:
        kind = "满版跨页"
    elif gap > 35:
        kind = "浅底跨页"
    else:
        kind = "近单页/弱影"
    return {
        "file": os.path.basename(path),
        "size": (w, h),
        "center_L": round(float(mid), 1),
        "edge_L": round(float(edge), 1),
        "gap": round(float(gap), 1),
        "paper_pct": round(float(paper), 1),
        "kind": kind,
    }


def cmd_diagnose(directory: str):
    files = sorted(glob.glob(os.path.join(directory, "page_*.jpg")) +
                   glob.glob(os.path.join(directory, "page_*.png")))
    if not files:
        files = sorted(glob.glob(os.path.join(directory, "*.jpg")) +
                       glob.glob(os.path.join(directory, "*.png")))
    print(f"{'file':16} {'亮部%':>7} {'中缝L':>7} {'边纸L':>7} {'差值':>7}  分类")
    for f in files:
        s = analyze(f)
        print(f"{s['file']:16} {s['paper_pct']:7.1f} {s['center_L']:7.1f} "
              f"{s['edge_L']:7.1f} {s['gap']:7.1f}  {s['kind']}")


# ---------- 确定性亮度校正（不重绘） ----------

def _paper_profile(L: np.ndarray, q: float = 85) -> np.ndarray:
    """逐列取纸张高亮度分位数，得到背景亮度剖面（避开深色插画/文字）。"""
    return np.percentile(L, q, axis=0).astype(np.float32)


def _smooth1d(x: np.ndarray, k: int = 61) -> np.ndarray:
    k = k if k % 2 == 1 else k + 1
    ker = cv2.getGaussianKernel(k, k / 6.0).flatten()
    return np.convolve(x, ker, mode="same")


def flatten(in_path: str, out_path: str, compare_path: str = "",
            ref_level: float = 233.0, gain_lo: float = 0.96, gain_hi: float = 1.4,
            crease_extra: float = 0.16, crease_half: int = 18, paper_q: float = 85) -> dict:
    img = cv2.imread(in_path, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(in_path)
    h, w = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L, A, B = cv2.split(lab)

    prof = _smooth1d(_paper_profile(L, paper_q))
    col_gain = np.clip(ref_level / np.clip(prof, 1.0, 255.0), gain_lo, gain_hi)

    xs = np.arange(w, dtype=np.float32)
    cx = w / 2.0
    band = np.clip(1.0 - np.abs(xs - cx) / crease_half, 0.0, 1.0)
    gain = (col_gain * (1.0 + crease_extra * band))[None, :]

    Lout = np.clip(L.astype(np.float32) * gain, 0, 255).astype(np.uint8)
    out = cv2.cvtColor(cv2.merge([Lout, A, B]), cv2.COLOR_LAB2BGR)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    cv2.imwrite(out_path, out, [cv2.IMWRITE_JPEG_QUALITY, 95])

    c = w // 2
    stats = {
        "center_before": float(L[:, c - 12:c + 12].mean()),
        "center_after": float(Lout[:, c - 12:c + 12].mean()),
    }
    if compare_path:
        hh = min(img.shape[0], out.shape[0])
        a = cv2.resize(img, (int(img.shape[1] * hh / img.shape[0]), hh))
        b = cv2.resize(out, (int(out.shape[1] * hh / out.shape[0]), hh))
        combo = np.hstack([a, b])
        cv2.imwrite(compare_path, combo, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return stats


def cmd_flatten(args):
    s = flatten(args.input, args.output, args.compare or "",
                ref_level=args.ref_level, gain_hi=args.gain_hi,
                crease_extra=args.crease_extra, crease_half=args.crease_half)
    print("done:", args.output)
    print(f"  中缝亮度 前 {s['center_before']:.1f} -> 后 {s['center_after']:.1f}")


def cmd_flatten_dir(args):
    os.makedirs(args.output_dir, exist_ok=True)
    if args.compare_dir:
        os.makedirs(args.compare_dir, exist_ok=True)
    files = sorted(glob.glob(os.path.join(args.input_dir, "*.jpg")) +
                   glob.glob(os.path.join(args.input_dir, "*.png")))
    for f in files:
        base = os.path.basename(f)
        out = os.path.join(args.output_dir, base)
        cmp = os.path.join(args.compare_dir, base) if args.compare_dir else ""
        try:
            s = flatten(f, out, cmp, ref_level=args.ref_level, gain_hi=args.gain_hi,
                        crease_extra=args.crease_extra, crease_half=args.crease_half)
            print(f"{base}: 中缝 {s['center_before']:.1f} -> {s['center_after']:.1f}")
        except Exception as e:  # noqa: BLE001
            print(f"{base}: 跳过 ({e})")


def main():
    p = argparse.ArgumentParser(description="跨页扫描件中缝暗带诊断与亮度校正")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("diagnose", help="扫描目录并诊断每页页型与中缝暗度")
    d.add_argument("directory")

    f = sub.add_parser("flatten", help="单页亮度拉平（不重绘）")
    f.add_argument("input")
    f.add_argument("output")
    f.add_argument("--compare", default="", help="可选：原图/结果对照条输出路径")
    f.add_argument("--ref-level", type=float, default=233.0)
    f.add_argument("--gain-hi", type=float, default=1.4)
    f.add_argument("--crease-extra", type=float, default=0.16)
    f.add_argument("--crease-half", type=int, default=18)

    fd = sub.add_parser("flatten-dir", help="批量亮度拉平整个目录")
    fd.add_argument("input_dir")
    fd.add_argument("output_dir")
    fd.add_argument("--compare-dir", default="")
    fd.add_argument("--ref-level", type=float, default=233.0)
    fd.add_argument("--gain-hi", type=float, default=1.4)
    fd.add_argument("--crease-extra", type=float, default=0.16)
    fd.add_argument("--crease-half", type=int, default=18)

    args = p.parse_args()
    if args.cmd == "diagnose":
        cmd_diagnose(args.directory)
    elif args.cmd == "flatten":
        cmd_flatten(args)
    elif args.cmd == "flatten-dir":
        cmd_flatten_dir(args)


if __name__ == "__main__":
    main()
