#!/usr/bin/env python3
"""
apply_cr7.py - Wires the CR7 (SIU) song into this PSXFunkin (Potage) tree.
Run from the repo root. Idempotent: running it twice changes nothing.
Keeps each file's own line endings (CRLF / LF).
"""
import re, sys

DUR = 8890   # centiseconds of the song (88.8 s + margin), used by XA_LENGTH

def edit(path, fn):
    s = open(path, 'rb').read().decode('utf-8')
    crlf = '\r\n' in s
    new = fn(s.replace('\r\n', '\n'))
    open(path, 'wb').write((new.replace('\n', '\r\n') if crlf else new).encode('utf-8'))

def after(s, anchor, add, tag, done=None):
    if (done or add.strip()) in s:
        return s
    if anchor not in s:
        sys.exit("apply_cr7: anchor not found for: " + tag)
    return s.replace(anchor, anchor + add, 1)

def stage_h(s):
    s = after(s, "\tStageId_SuVecindad,\n", "\tStageId_Cr7,\n", "stage.h enum", "StageId_Cr7,")
    s = after(s, '#include "stages/vecindad.h"\n', '#include "stages/cr7.h"\n', "stage.h include")
    return s

def stagedef(s):
    entry = ('\t{ //StageId_Cr7\n'
             '\t\t//Characters\n'
             '\t\t{"\\\\CHAR\\\\BF.CHR;1",        FIXED_DEC(60,1),   FIXED_DEC(100,1)},\n'
             '\t\t{"\\\\CHAR\\\\CRISTIANO.CHR;1", FIXED_DEC(-100,1), FIXED_DEC(100,1)},\n'
             '\t\t{NULL,                       FIXED_DEC(0,1),    FIXED_DEC(-10,1)},\n'
             '\t\t\n'
             '\t\t//Stage background\n'
             '\t\tBack_Cr7_New,\n'
             '\t\t\n'
             '\t\t//Song info\n'
             '\t\t5, 1,\n'
             '\t\tXA_Cr7, 0,\n'
             '\t\t\n'
             '\t\tStageId_Cr7, 0\n'
             '\t},\n')
    anchor = "\t\tStageId_SuVecindad, 0\n\t},\n"
    return after(s, anchor, entry, "stagedef entry", "StageId_Cr7, 0")

def stage_c(s):
    old = "this->health -= (note->type & NOTE_FLAG_SUSTAIN) ? DRAIN_SUSTAIN : DRAIN_NOTE;"
    new = ("this->health -= (stage.stage_id == StageId_Cr7) ? 100 : "
           "((note->type & NOTE_FLAG_SUSTAIN) ? DRAIN_SUSTAIN : DRAIN_NOTE); //CR7 drains less per note")
    if new not in s:
        if old not in s: sys.exit("apply_cr7: anchor not found for: drain amount")
        s = s.replace(old, new, 1)
    old = "if (stage.stage_id == StageId_Nocturnal)\n"
    new = "if (stage.stage_id == StageId_Nocturnal || stage.stage_id == StageId_Cr7)\n"
    if new not in s:
        if old not in s: sys.exit("apply_cr7: anchor not found for: drain condition")
        s = s.replace(old, new, 1)
    return s

def audio_h(s):
    s = after(s, "  XA_Week4A, //WEEK4A.XA\n", "  XA_Week5A, //WEEK5A.XA\n", "audio.h file", "XA_Week5A,")
    s = after(s, "  XA_SuVecindad,\n", "  //WEEK5A.XA (CR7)\n  XA_Cr7,\n", "audio.h track", "XA_Cr7,")
    return s

def audio_def(s):
    s = after(s, "\t{XA_Week4A, XA_LENGTH(16771)}, //XA_SuVecindad\n",
              "\t//WEEK5A.XA (CR7)\n\t{XA_Week5A, XA_LENGTH(%d)}, //XA_Cr7\n" % DUR, "audio_def track", "XA_Cr7")
    s = after(s, '\t"\\\\SONGS\\\\WEEK4A.MUS;1", //XA_Week4A\n',
              '\t"\\\\SONGS\\\\WEEK5A.MUS;1", //XA_Week5A\n', "audio_def path", "XA_Week5A")
    return s

def menu(s):
    a = '{StageId_SuVecindad, 0xFFB7D954, "SU VECINDAD", 12},\n'
    add = '\t\t\t\t{StageId_Cr7, 0xFF1E8A4B, "CR7 SIU", 1},\n'
    if "StageId_Cr7" in s: return s
    if a not in s: sys.exit("apply_cr7: anchor not found for: menu freeplay")
    return s.replace(a, a + add, 1)

def mk_tim(s):
    if "iso/images/stages/cr7/back.arc" in s: return s
    a = "\tiso/images/stages/vecindad/back.arc \\\n"
    if a not in s: sys.exit("apply_cr7: anchor not found for: Makefile.tim list")
    s = s.replace(a, a + "\tiso/images/stages/cr7/back.arc \\\n\tiso/images/characters/cristiano/main.arc \\\n", 1)
    a = "iso/images/characters/luigi/main.arc: iso/images/characters/luigi/luigi0.tim iso/images/characters/luigi/luigi1.tim\n"
    if a not in s: sys.exit("apply_cr7: anchor not found for: Makefile.tim rule")
    rule = ("\n# CR7 (SIU)\n"
            "iso/images/stages/cr7/back.arc: iso/images/stages/cr7/back0.tim\n"
            "iso/images/characters/cristiano/main.arc: $(addprefix iso/images/characters/cristiano/,$(addsuffix .tim,idle0 idle1 idle2 left down up right))\n")
    return s.replace(a, a + rule, 1)

def xml(s):
    if "cristiano.chr" in s: return s
    a = '\t\t\t\t<!-- BF Luigi assets -->\n'
    if a not in s: sys.exit("apply_cr7: anchor not found for: funkin.xml chars")
    s = s.replace(a, ('\t\t\t\t<!-- Cristiano assets (CR7) -->\n'
        '\t\t\t\t<file name = "cristiano.chr" type = "data" source = "iso/data/characters/cristiano.chr"/>\n'
        '\t\t\t\t<file name = "cristiano.arc" type = "data" source = "iso/images/characters/cristiano/main.arc"/>\n\n') + a, 1)
    a = '\t\t\t<!-- Character assets -->\n'
    if a not in s: sys.exit("apply_cr7: anchor not found for: funkin.xml week dir")
    s = s.replace(a, ('\t\t\t<!-- Week5 assets (CR7) -->\n\t\t\t<dir name = "week5">\n'
        '\t\t\t\t<file name = "back.arc" type = "data" source = "iso/images/stages/cr7/back.arc"/>\n\t\t\t\t\n'
        '\t\t\t\t<file name = "5.1e.cht" type = "data" source = "iso/data/songs/cr7/cr7.cht"/>\n'
        '\t\t\t\t<file name = "5.1n.cht" type = "data" source = "iso/data/songs/cr7/cr7.cht"/>\n'
        '\t\t\t\t<file name = "5.1h.cht" type = "data" source = "iso/data/songs/cr7/cr7.cht"/>\n'
        '\t\t\t</dir>\n\n') + a, 1)
    a = '<file name = "week4a.mus" type = "xa" source = "iso/songs/week4a.mus"/>\n'
    if a not in s: sys.exit("apply_cr7: anchor not found for: funkin.xml xa")
    return s.replace(a, a + '\t\t\t\t<file name = "week5a.mus" type = "xa" source = "iso/songs/week5a.mus"/>\n', 1)

for path, fn in (("src/psx/stage.h", stage_h), ("src/psx/stagedef_disc1.h", stagedef),
                 ("src/psx/stage.c", stage_c), ("src/psx/audio.h", audio_h),
                 ("src/psx/audio_def.h", audio_def), ("src/menu/menu.c", menu),
                 ("Makefile.tim", mk_tim), ("funkin.xml", xml)):
    edit(path, fn)
print("CR7 integrated")
