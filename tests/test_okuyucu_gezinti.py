"""Okuyucu Geri / İleri (MOT-HRT-19b-3): gezinti yığını, bağ açınca ileri silinir, düğme uçta kapalı."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
JS = KOK / "harita" / "kokpit.js"
NODE = shutil.which("node")


def node(kod: str) -> object:
    tam = "const k=require(process.argv[1]);const N=(y)=>({ok:true,yol:y,ad:y,md:'x'});" + kod
    r = subprocess.run([NODE or "node", "-e", tam, str(JS)], capture_output=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@unittest.skipUnless(NODE, "node yok")
class OkuyucuGezinti(unittest.TestCase):
    def test_yigin_geri_ileri(self) -> None:
        s = node(
            "let g=k.gezintiYeni();g=k.gezintiBagla(g,N('a'));g=k.gezintiBagla(g,N('b'));g=k.gezintiBagla(g,N('c'));"
            "g=k.gezintiGeri(g);g=k.gezintiGeri(g);const a=k.gezintiSonuc(g).yol;g=k.gezintiIleri(g);"
            "console.log(JSON.stringify([a,k.gezintiSonuc(g).yol]))"
        )
        self.assertEqual(s, ["a", "b"])

    def test_bagla_ileri_yigini_siler(self) -> None:
        s = node(
            "let g=k.gezintiYeni();['a','b','c'].forEach(y=>{g=k.gezintiBagla(g,N(y))});"
            "g=k.gezintiGeri(g);g=k.gezintiGeri(g);g=k.gezintiBagla(g,N('d'));"
            "console.log(JSON.stringify([g.yigin.map(x=>x.yol),g.i,k.gezintiIleri(g)===g]))"
        )
        self.assertEqual(s, [["a", "d"], 1, True])

    def test_uclarda_duz(self) -> None:
        s = node(
            "let g=k.gezintiYeni();g=k.gezintiBagla(g,N('a'));const g1=k.gezintiGeri(g);const g2=k.gezintiIleri(g);"
            "console.log(JSON.stringify([g1===g,g2===g]))"
        )
        self.assertEqual(s, [True, True])

    def test_ayni_not_tekrar_yigmaz(self) -> None:
        s = node("let g=k.gezintiYeni();g=k.gezintiBagla(g,N('a'));g=k.gezintiBagla(g,N('a'));console.log(g.yigin.length)")
        self.assertEqual(s, 1)

    def test_dugme_uclarda_kapali(self) -> None:
        s = node(
            "let g=k.gezintiYeni();g=k.gezintiBagla(g,N('a'));const bir=k.okuyucuHtml(N('a'),g);"
            "g=k.gezintiBagla(g,N('b'));const iki=k.okuyucuHtml(N('b'),g);g=k.gezintiGeri(g);const ort=k.okuyucuHtml(N('a'),g);"
            "const d=(h,c)=>new RegExp('class=\"'+c+'\" disabled').test(h);"
            "console.log(JSON.stringify([d(bir,'okgeri'),d(bir,'okileri'),d(iki,'okgeri'),d(iki,'okileri'),d(ort,'okgeri'),d(ort,'okileri')]))"
        )
        self.assertEqual(s, [True, True, False, True, True, False])

    def test_gezintisiz_cagri_dugmesiz(self) -> None:
        s = node("console.log(JSON.stringify(k.okuyucuHtml(N('a')).includes('okgeri')))")
        self.assertEqual(s, False)


if __name__ == "__main__":
    unittest.main()
