"""Portable Windows launcher. No machine-wide setup, no model upload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parent
RT = ROOT / "runtime"
DATA = ROOT / "data"
PREP = DATA / "prepared"
TERM = RT / "terminal"
V9 = "f5fb874cb53a81f182578e4bef41a164b404ae29c5b4cff225bcf0cfc3890b8a"
TRUNK = "qwen4-35b-a3b-trunk40.gguf"
GIB = 1024**3
FILES = json.loads((ROOT / "weights.json").read_text("utf-8"))
SIZES = {TRUNK: 19922402432, "pack-trunk40/dense.bin": 809652736,
         "mtp-rt-iq4xs/experts.bin": 553648128, "mtp-rt-iq4xs/dense.bin": 67713024,
         "expert-profile.bin": 81944, "mtp-rt-iq4xs/draft_vocab.bin": 425196}
REQUIRED = ["pack-trunk40/"+s for s in ("index.txt", "native_experts.txt",
            "tokenizer/vocab.json", "tokenizer/merges.txt", "tokenizer/tokenizer.json",
            "tokenizer/chat_template.jinja", "tokenizer/token_type.json")]
REQUIRED += ["mtp-rt-iq4xs/dense.txt", "mtp-rt-iq4xs/experts.txt"]

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

V6 = "30baf0345bad8a80a371d2fc09355c4933daacae7a14cb01c745f9ac8e215b03"
V9_ONLY = ("STRATA_TOPK_SPLIT", "STRATA_SELECT_TWO_PASS", "STRATA_ATTN_MERGE_V2")

def profile(mode, port=8080, data=DATA, runtime=RT, preset="v9", original=False):
    if mode not in ("128k", "256k") or preset not in ("v6", "v9"):
        raise ValueError("预设不存在")
    def expand(v):
        if isinstance(v, dict):
            return {k: expand(x) for k, x in v.items()}
        if isinstance(v, list):
            return [expand(x) for x in v]
        if isinstance(v, str):
            return v.replace("{mode}", mode).replace("@data/", data.as_posix()+"/").replace(
                "@runtime/", runtime.as_posix()+"/")
        return v
    p = expand(json.loads((ROOT/"profiles"/f"{preset}-q4_0-{mode}.json").read_text("utf-8")))
    if original:
        exe = runtime/"v6"/"strata.exe"
        if preset!="v6" or not exe.is_file() or digest(exe)!=V6:
            raise ValueError("仅支持 --preset v6 搭配哈希匹配的 runtime/v6/strata.exe")
        p["exe"] = exe.as_posix()
        p["slot_save_path"] += "-original"
        p["notes"]["binary"] = "V6 original"
    p["port"] = port
    p["args"][p["args"].index("--max-context")+1] = {"128k":"131072","256k":"262144"}[mode]
    if p["host"] != "127.0.0.1" or not 1024 <= port <= 65535:
        raise ValueError("请使用本机回环地址和 1024–65535 端口")
    return p

def check_hash(path, item):
    if path.stat().st_size != item["size"] or digest(path) != item["sha256"]:
        raise ValueError(f"校验失败。请检查或移走文件后重试：{path}")

def fetch(item, path, opener=urllib.request.urlopen):
    """Resume only when server confirms the offset. Never overwrite a supplied GGUF."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        print("核验已有文件", path.name, flush=True)
        check_hash(path, item)
        return
    part = path.with_suffix(path.suffix+".part")
    total = item["size"]
    for attempt in range(5):
        offset = part.stat().st_size if part.exists() else 0
        if offset == total:
            break
        if offset > total:
            raise ValueError(f"临时文件异常，请检查 {part}")
        req = urllib.request.Request(item["url"], headers={"Range":f"bytes={offset}-"} if offset else {})
        try:
            with opener(req, timeout=90) as response:
                if response.status == 206:
                    prefix = f"bytes {offset}-"
                    cr = response.headers.get("Content-Range", "")
                    if not cr.startswith(prefix) or not cr.endswith(f"/{total}"):
                        raise ValueError("断点响应不匹配，已停止写入")
                elif response.status == 200:
                    offset = 0
                else:
                    raise OSError(f"HTTP {response.status}")
                with part.open("ab" if offset else "wb") as out:
                    while block := response.read(4*1024**2):
                        offset += len(block)
                        if offset > total:
                            raise ValueError("下载大小超出锁定版本")
                        out.write(block)
                        print(f"\r{path.name}  {offset/total:.1%}  {offset/GIB:.2f}/{total/GIB:.2f} GiB", end="", flush=True)
            if offset == total:
                break
            raise OSError("下载中断")
        except OSError as e:
            if attempt == 4:
                raise
            print(f"\n{e}，稍后续传")
            time.sleep(2**attempt)
    print("\n校验 SHA256 …", flush=True)
    check_hash(part, item)
    part.rename(path)

def tool(name, *args):
    subprocess.run([sys.executable, "-B", str(TERM/"tools"/(name+".py")), *map(str,args)],
                   check=True, cwd=TERM)

def ready(folder):
    return (all((folder/k).is_file() and (folder/k).stat().st_size == v for k,v in SIZES.items())
            and all((folder/k).is_file() and (folder/k).stat().st_size for k in REQUIRED))

def convert(first, stage):
    stage.mkdir(parents=True, exist_ok=True)
    mtp = stage/"mtp-rt-iq4xs"
    print("正在从第一分片提取 40 层主模型和第 41 层 MTP …", flush=True)
    tool("qwen4_split_gguf", "--gguf", first, "--out", stage/TRUNK)
    tool("qwen4_mtp_rt", "--gguf", first, "--out", mtp, "--experts", "native")
    shutil.copyfile(TERM/"data/draft_vocab.bin", mtp/"draft_vocab.bin")
    tool("iq_pack", "--gguf", stage/TRUNK, "--out", stage/"pack-trunk40", "--compat-bf16")
    tool("qwen4_neutral_profile", stage/"expert-profile.bin")
    if not ready(stage):
        raise ValueError("转换结果不完整，请保留原始权重并查看上方工具输出")

def prepare():
    if PREP.exists() and not ready(PREP):
        raise ValueError("data/prepared 不完整，请将它移出后重试")
    files = [(item, DATA/"weights"/item["file"]) for item in FILES]
    fresh = not ready(PREP)
    needed = files if fresh else files[1:]
    stamp = DATA/"verified.json"
    old = json.loads(stamp.read_text("utf-8")) if stamp.exists() else {}
    def sig(i,p):
        return [i["sha256"], p.stat().st_size, p.stat().st_mtime_ns] if p.exists() else None
    todo = [(i,p) for i,p in needed if not p.exists() or old.get(i["file"])!=sig(i,p)]
    download = sum(i["size"] for i,p in todo if not p.exists())
    disk = sum(max(0,i["size"]-(q.stat().st_size if (q:=p.with_suffix(".gguf.part")).exists() else 0))
               for i,p in todo if not p.exists())
    stage = DATA/"preparing"
    allocated = sum(min((stage/k).stat().st_size,v) for k,v in SIZES.items() if (stage/k).is_file())
    reserve = (sum(SIZES.values())-allocated if fresh else 0) + 2*GIB
    if shutil.disk_usage(DATA).free < disk + reserve:
        raise OSError(f"可用空间不足，还需预留约 {(disk+reserve)/GIB:.1f} GiB")
    if download:
        print(f"从 Hugging Face 下载至本机，最多 {download/GIB:.2f} GiB。Ctrl+C 中断，下次续传。")
    for i,p in todo:
        fetch(i,p)
        old[i["file"]] = sig(i,p)
        tmp = stamp.with_suffix(".tmp")
        tmp.write_text(json.dumps(old), "utf-8")
        tmp.replace(stamp)
    if fresh:
        convert(files[0][1], stage)
        stage.rename(PREP)
        print("转换完成。验证对话后可手动移走 00001-of-00002.gguf 以释放约 19 GiB。")

def hardware(allow_other=False):
    smi = Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32/nvidia-smi.exe"
    row = subprocess.check_output([str(smi),"-i","0","--query-gpu=name,memory.total,memory.free,compute_cap,driver_version",
                                  "--format=csv,noheader,nounits"], text=True).strip()
    name,total,free,cc,driver = map(str.strip,row.split(","))
    print(f"GPU 0  {name}  {free}/{total} MiB 可用  SM {cc}  驱动 {driver}")
    import psutil
    ram = psutil.virtual_memory()
    print(f"内存 {ram.available/GIB:.1f}/{ram.total/GIB:.1f} GiB 可用")
    if cc!="8.9" or int(total)<12000 or int(driver.split('.')[0])<580:
        raise ValueError("该构建面向 SM 8.9、12 GB 及以上显存、支持 CUDA 13 的驱动")
    if not re.fullmatch(r"(NVIDIA )?GeForce RTX 4070 Ti",name,re.I) or ram.total<46*GIB:
        if not allow_other:
            raise ValueError("非参考配置。请先阅读 README 的硬件说明，再决定是否加 --allow-other")
    if ram.available<8*GIB or int(free)<3072:
        raise ValueError("可用内存或显存不足，请关闭其他推理进程后重试")
    print("共用参数 q4_0，spec 3，10 个工作线程，预留 1536 MiB。")

@contextmanager
def single_instance():
    import msvcrt
    with (DATA/"launcher.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as exc:
            raise RuntimeError("同目录已有启动器在运行") from exc
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)

def serve(p, show=True):
    cfg=DATA/"active.json"
    for folder in [DATA/"logs",Path(p["slot_save_path"])]:
        folder.mkdir(parents=True,exist_ok=True)
    cfg.write_text(json.dumps(p,ensure_ascii=False,indent=2),"utf-8")
    url=f"http://127.0.0.1:{p['port']}"
    env=dict(os.environ, PATH=str(RT/"bin")+";"+os.environ["PATH"], PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    for key in V9_ONLY:
        env.pop(key, None)
    env.update(p["env"])
    args=[sys.executable,"-B","serve/server.py","--engine","strata","--config",str(cfg),
          "--host","127.0.0.1","--port",str(p["port"])]
    proc=subprocess.Popen(args,cwd=TERM,env=env)
    local=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for _ in range(180):
            if proc.poll() is not None:
                raise RuntimeError(f"服务已退出，返回码 {proc.returncode}，请查看 data/logs")
            try:
                with local.open(url+"/health",timeout=2) as res:
                    h=json.load(res)
                cap=int(p["args"][p["args"].index("--max-context")+1])
                if h.get("loaded") and h.get("service")=="strata" and h.get("model")==p["model_name"] and h.get("max_context")==cap:
                    break
            except (OSError,ValueError):
                pass
            time.sleep(1)
        else:
            raise TimeoutError("模型加载超时")
        print(f"服务就绪  {url}   API  {url}/v1   按 Ctrl+C 停止",flush=True)
        if show:
            webbrowser.open(url)
        if proc.wait():
            raise RuntimeError("服务异常退出")
    finally:
        if proc.poll() is None:
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(timeout=10)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--preset", choices=["v6","v9"], default="v9")
    parser.add_argument("--original-v6", action="store_true")
    parser.add_argument("--menu", action="store_true")
    parser.add_argument("--mode",choices=["128k","256k"],default="128k")
    parser.add_argument("--port",type=int,default=8080)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--allow-other",action="store_true")
    parser.add_argument("--no-browser",action="store_true")
    opt=parser.parse_args()
    if digest(RT/"bin/strata.exe")!=V9:
        raise ValueError("V9 引擎校验失败，请重新解压发布包")
    hardware(opt.allow_other)
    if opt.menu:
        print("\n1   V9 + q4_0    128K  (默认)\n2   V9 + q4_0    256K\n3   V6 参数 + q4_0    128K  (V9 引擎)\n4   V6 参数 + q4_0    256K  (V9 引擎)")
        choice=input("选择 1–4，直接回车使用 1：").strip() or "1"
        if choice not in ("1","2","3","4"):
            raise ValueError("无效选项")
        opt.preset="v9" if choice in ("1","2") else "v6"
        opt.mode="128k" if choice in ("1","3") else "256k"
    p=profile(opt.mode,opt.port,preset=opt.preset,original=opt.original_v6)
    print("预设",p["notes"]["profile"],"  实际引擎",p["notes"]["binary"])
    print("环境变量",json.dumps(p["env"]))
    print("模型目录",DATA,"  可用空间",round(shutil.disk_usage(ROOT).free/GIB,1),"GiB")
    if opt.check:
        print("主模型已准备" if ready(PREP) else "尚未准备主模型，首次启动将下载并转换")
        return
    DATA.mkdir(exist_ok=True)
    with single_instance():
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",opt.port))
        prepare()
        serve(p,not opt.no_browser)

if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已停止")
    except Exception as error:
        print("\n启动失败：",error,file=sys.stderr)
        sys.exit(1)

