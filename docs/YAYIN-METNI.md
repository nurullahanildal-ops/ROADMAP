# Yayın metni (taslak)

GitHub sayfası için. Kaynak: YAY-HER-1g (README), YAY-HER-1m (tarayıcıyla paylaşım). Bu metinde başka bir projeye ya da kişiye ait bilgi yok;
öyle kalmalı (YAY-HER-1d).

## About (≤ 350 karakter)

TR:

> Claude Code için yol haritası skill'i: Obsidian notlarından sıradaki işi, kaldığın yeri ve sorunları çıkarır. Her işi kanıtla
> kapatır, oturum sonunda SONRAKİ ADIM kartı verir. Fikirden plana başlangıç hattı, kod kapısı, alt ajanla plan yürütücü. Yalnız
> Python standart kitaplığı.

EN:

> Roadmap skill for Claude Code: turns Obsidian notes into the next task, where-we-left-off and issue flow. Closes every task with
> evidence and ends each session with a NEXT STEP card. Idea-to-plan pipeline, code gate, subagent plan runner. Pure Python stdlib.

Topics: `claude-code` `claude-skill` `obsidian` `roadmap` `project-management` `ai-agents` `python`

## README

Tek kaynak kökteki `README.md` (TR) ve `README.en.md` (EN); burada kopyası tutulmaz (YAY-HER-1g). `tests/test_readme.py`
iki dilin aynı komutları anlattığını, kurulumun çok platform olduğunu ve motor komutlarının gerçek olduğunu denetler.

Repo açılınca güncellenecekler: README'lerdeki `<repo-url>`; `plugin.json` `repository` / `homepage` / `author` ve
`marketplace.json` `owner` (repo adresi ve görünen ad kişiden; repo açma kişide, K-0045). Görünen ad git `user.name` ise
gizlilik denetimi (`yh gizlilik`) onu bulgu sayar; bu alanlar için istisna kararı da o maddede verilir.
