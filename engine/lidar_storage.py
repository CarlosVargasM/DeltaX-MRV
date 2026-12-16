"""Retain original NASA HDF5 files, reuse valid originals, and download concurrently."""
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from urllib.parse import urlsplit,unquote
import re

def download_originals(granules,root,allowed_hosts):
    import earthaccess,h5py
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    def one(gr):
        try:
            urls=[u for u in gr["links"] if urlsplit(u).scheme=="https"
                  and (urlsplit(u).hostname or "").endswith(allowed_hosts)
                  and urlsplit(u).path.lower().endswith((".h5",".hdf5"))]
            if not urls:raise RuntimeError("no trusted HDF5 link")
            directory=root/re.sub(r"[^A-Za-z0-9_.-]","_",gr["id"])
            directory.mkdir(parents=True,exist_ok=True)
            expected=directory/Path(unquote(urlsplit(urls[0]).path)).name
            if expected.is_file() and h5py.is_hdf5(expected):
                # Require a marker written only after the download returned successfully.
                if expected.with_name(expected.name+".complete").is_file():return gr,[expected],None
            paths=[Path(x) for x in earthaccess.download([urls[0]],local_path=str(directory),provider=gr["id"].split("-",1)[-1])]
            files=[x for x in paths if x.is_file() and x.suffix.lower() in (".h5",".hdf5") and h5py.is_hdf5(x)]
            if not files:raise RuntimeError("no valid HDF5 downloaded")
            for x in files:x.with_name(x.name+".complete").write_text(str(x.stat().st_size))
            return gr,files,None
        except Exception as error:return gr,[],error
    # Standard executor selects concurrency based on available runner resources.
    with ThreadPoolExecutor() as pool:
        tasks=[pool.submit(one,gr) for gr in granules]
        for task in as_completed(tasks):yield task.result()
