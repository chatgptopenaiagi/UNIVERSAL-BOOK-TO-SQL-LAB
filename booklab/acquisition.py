"""Edition-specific offline catalogue and bounded eBible acquisition."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from urllib.request import HTTPRedirectHandler, build_opener

from .edition_audit import manifest_check, safe_zip

CATALOG = {
    "engwebp":("en","World English Bible","Protestant edition"),
    "ronbl":("ro","Biblia Liberă","Romanian draft New Testament"),
    "deu1912":("de","Lutherbibel 1912","1912 German edition"),
    "deuelo":("de","Darby Unrevidierte Elberfelder","Unrevised Elberfelder 1905"),
}
PINNED = {"engwebp":"97241a139e4ef0f0e8e544b28eb56e2cf2f3ccfdb7f40856851eb333e5065c1a"}


def catalog(language=None):
    return [{"id":key,"language":lang,"title":name,"edition":edition,"format":"usfm",
             "publisher":"eBible.org","license":"Public domain","rights":f"https://ebible.org/{key}/copyright.htm",
             "details":f"https://ebible.org/find/details.php?id={key}"}
            for key,(lang,name,edition) in CATALOG.items() if not language or lang==language]


class PublisherRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, message, headers, newurl):
        from urllib.parse import urlsplit
        loc = urlsplit(newurl)
        if loc.scheme!="https" or loc.hostname!="ebible.org" or loc.port not in {443,None} or loc.username:
            raise ValueError("Unexpected publisher redirect")
        return super().redirect_request(req,fp,code,message,headers,newurl)


def acquire(edition, destination, local=None):
    """Snapshot one edition; an existing content-addressed receipt is idempotent."""
    if edition not in CATALOG:raise ValueError("Unknown publisher edition id")
    record, = (r for r in catalog() if r["id"]==edition)
    url = f"https://ebible.org/Scriptures/{edition}_usfm.zip"
    destination = Path(destination)
    destination.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        stage = Path(tmp)/"snapshot"
        stage.mkdir()
        target = stage/(edition+"_usfm.zip")
        h = sha256()
        total = 0
        resumed=0
        if not local:
            from .transfers import download
            resumed=download(build_opener(PublisherRedirects),url,edition,destination,target)
        with (Path(local) if local else target).open("rb") as src:
            if local and Path(local).stat().st_size>128*1024**2:
                raise ValueError("Source exceeds the single-edition download limit")
            from contextlib import nullcontext
            output=target.open("xb") if local else nullcontext(None)
            with output as out:
                while chunk:=src.read(1024*1024):
                    total+=len(chunk)
                    if total>128*1024**2:
                        raise ValueError("Source exceeds the single-edition download limit")
                    h.update(chunk)
                    if out:out.write(chunk)
        checksum=h.hexdigest()
        if edition in PINNED and checksum!=PINNED[edition]:
            raise ValueError("Publisher revision differs from pinned edition. Review the new identity and rights.")
        with safe_zip(target) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".usfm")]
            if not members or not all(n.lower().endswith(edition.lower()+".usfm") for n in members):
                raise ValueError("USFM member names do not identify the selected edition")
            if archive.testzip() is not None:
                raise ValueError("Archive CRC mismatch")
            covered=manifest_check(archive)
            if set(members)-set(covered):
                raise ValueError("Publisher digest list does not cover every USFM member")
        receipt = {**record,"source_url":url,"method":"offline archive" if local else "publisher HTTPS",
            "bytes":total,"resumed_bytes":resumed,"sha256":checksum,"publisher_hashes_checked":len(covered),
            "acquired_utc":datetime.now(timezone.utc).isoformat(),"signature_authentication":"UNVERIFIED",
            "verified_publisher_snapshot":checksum==PINNED.get(edition)}
        # For manually supplied, unpinned archives the embedded manifest alone is
        # insufficient evidence to authorize redistribution of that specific file.
        receipt["public_packaging"]=receipt["verified_publisher_snapshot"]
        (stage/"receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
        final = destination/(edition+"-"+checksum)
        try:
            stage.rename(final)
        except OSError:
            if not final.is_dir():
                raise
            original=final/target.name
            if sha256(original.read_bytes()).hexdigest()!=checksum or not (final/"receipt.json").is_file():
                raise ValueError("Existing acquisition is incomplete or corrupt")
        return final


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="action",required=True)
    listing=commands.add_parser("list")
    listing.add_argument("--language",choices=("ro","de","en"))
    one=commands.add_parser("acquire")
    one.add_argument("--edition",choices=CATALOG,required=True)
    one.add_argument("--destination",type=Path,required=True)
    one.add_argument("--local",type=Path)
    opts=cli.parse_args()
    print(json.dumps(catalog(opts.language),ensure_ascii=False,indent=2) if opts.action=="list"
          else acquire(opts.edition,opts.destination,opts.local))
