# Task: Chinese translation of the mission briefings

KKnD Xtreme (1997), a dark comedy about war after a nuclear catastrophe, gets Chinese texts. Translate the two files in your
current directory `art/design/briefing_text/` into Simplified Chinese. Work alone until finished; write only in this directory.

- `missions_en.txt` -> `missions_zh.txt`: 30 missions, 20 added missions, and the longer version of those 20 that scrolls
  over the screen. Keep the `[...]` headings exactly, one empty line between entries.
- `videos_en.txt` -> `videos_zh.txt`: what a computer terminal types beside the briefing videos, mostly jokes. Keep the
  `#### ` headings exactly.

Style: natural spoken Chinese of a briefing, not word for word; the orders must stay exact (numbers, directions, what to
protect or destroy). Jokes have to work in Chinese; replace a pun that cannot be translated by one that suits the place.
The Survivors are military and sarcastic, the Evolved solemn, archaic and superstitious.
Use the same words everywhere: Survivors 幸存者, Evolved 进化者, mutants 变种人, Freaks/Freakers 怪胎, Symmetrics 对称人 (the word of the
Evolved for the Survivors), Scourge 天灾, Earth Blood 大地之血, Chieftain 酋长, Warlord 军阀, Outpost 前哨站, Mobile Outpost
移动前哨站, Clanhall 氏族大厅, Power Station 发电站, Drill Rig 钻井, Mobile Derrick 移动钻井车, Oil Tanker 油罐车, Mekanik 机械师, Monster Truck 怪兽卡车,
Thunder Wasps 雷霆黄蜂, Wilbur Bomber 威尔伯轰炸机, sniper 狙击手, Resource Units 资源单位. Names of places are written by sound.

Width: a Chinese character or full-width punctuation mark counts 1, an ASCII character or space 0.5. No line begins with a
punctuation mark such as ，。！？、：；”）.
- `[mission n]`, `[added n]`: first line the title without leading spaces, then the text, at most 10 lines, each at most 26 wide.
  Fill the lines; do not break after every clause.
- `[scroll n]`: as in the English file each line is a line on the screen, `%` marks the title and `~` the start of a paragraph.
  Each line at most 28 wide. Not more lines than the English entry.
- videos: every file keeps exactly the number of lines it has in English, because the game types line n of the Chinese while it types
  line n of the English. Empty lines stay empty. Where one English sentence runs over several lines, spread the Chinese over
  the same lines from the top and leave the rest empty. Each line at most 13 wide. Numbers and their tables stay.

Write a small `check.py` that verifies headings, line counts, widths, forbidden line starts and that no English words are left except
names such as CD, RAM; run it until it is clean, then read your translation once more in full and improve what sounds stiff.

No git. Report in at most 8 lines, last line exactly `RESULT: OK` or `RESULT: FAILED`.
