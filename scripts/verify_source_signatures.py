"""Check the archived publisher signatures with the installed GnuPG default algorithms."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
def main(gpg,archives):
    with tempfile.TemporaryDirectory(dir=ROOT/".work") as tmp:
        stage=Path(tmp).resolve()
        cmd=[gpg.resolve(),"--homedir",".","--batch","--no-options","--no-autostart","--no-auto-key-retrieve"]
        def run(*args):
            p=subprocess.run([*cmd,*args],cwd=stage,stdin=subprocess.DEVNULL,capture_output=True,timeout=12)
            return p.returncode,p.stdout.decode("utf-8","replace"),p.stderr.decode("utf-8","replace")
        with ZipFile(archives/"engwebp_usfm.zip") as z:
            key=stage/"publisher.asc";key.write_bytes(z.read("keys.asc"))
        code,output,err=run("--dearmor","--output","publisher.gpg",key.name)
        if code:raise RuntimeError("Could not read the public key with GnuPG")
        expected="54D714D76956DA6673DC1EEA5F62009D93505F26"
        receipt={"key_source":"keys.asc in archived publisher USFM ZIP","key_file_sha256":sha256(key.read_bytes()).hexdigest(),
                 "published_fingerprint":expected,"published_fingerprint_url":"https://mljohnson.org/gpg.htm",
                 "publisher_key_directory":"https://ebible.org/faq.php","signing_digest":"SHA1, legacy DSA signing key",
                 "member_digest":"SHA-256","archives":{}}
        for path in sorted(archives.glob("engwebp_*.zip")):
            with ZipFile(path) as z:
                m=stage/(path.stem+".asc");m.write_bytes(z.read("signature.txt.asc"))
            code,output,error=run("--no-default-keyring","--keyring","./publisher.gpg","--status-fd","1","--verify",m.name)
            status=[line for line in output.splitlines() if line.startswith("[GNUPG:]") and any(k in line for k in ("VALIDSIG","ERRSIG","NO_PUBKEY","BADSIG","EXPKEYSIG","REVKEYSIG"))]
            receipt["archives"][path.name]={"exit_code":code,"valid_under_default_policy":code==0 and any("VALIDSIG" in v for v in status),
                "signature_status":status,"matches_published_fingerprint":any("VALIDSIG "+expected+" " in v for v in status)}
        receipt["external_key_authentication"]="VERIFIED against publisher fingerprint" if all(
            r["valid_under_default_policy"] and r["matches_published_fingerprint"] for r in receipt["archives"].values()
        ) and len(receipt["archives"])==2 else "UNVERIFIED"
        return receipt

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--gpg",type=Path,required=True);cli.add_argument("--archives",type=Path,required=True)
    opt=cli.parse_args();result=main(opt.gpg,opt.archives)
    (ROOT/"reports/source-signatures.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8");print(result)
