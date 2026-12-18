# CR7 (SIU) - port para nocturnalprotocol-psxfunkin (Potage engine)

Cancion `cr7` (Psych Engine -> PSX). Aparece en **Freeplay** como "CR7 SIU" (easy / normal / hard).

## Como subirlo a tu rama
1. Descomprime el zip en la raiz de tu repo (respeta las carpetas) y haz commit/push a `fnf-cristiano-ronaldo`.
   - Los archivos ya editados (stage.h/c, stagedef, audio, menu, Makefile.tim, funkin.xml, hud1.png/.tim)
     estan hechos sobre el HEAD actual de tu rama. Si tu rama cambia, en vez de sobrescribirlos corre:
     `python3 tools_port/apply_cr7.py` (idempotente, respeta CRLF).
2. Tu workflow de Actions ya hace el resto (convierte assets, compila, arma el disco).

## Archivos nuevos
- src/stages/cr7.c, cr7.h ................... stage (estadio, flashes, letras, oculta a Cristiano en las letras)
- iso/data/characters/cristiano.json ........ personaje (-> .chr)
- iso/images/characters/cristiano/ .......... sprites 8bpp (VRAM 448,256, paleta fila 483)
- iso/images/stages/cr7/back0.png ........... estadio 8bpp (VRAM 640,0 paleta 487, igual que tus otros stages)
- iso/data/songs/cr7/cr7.json ............... chart original + 192 eventos Add Camera Zoom nativos
- iso/songs/cr7/Inst.ogg, Voices.ogg + iso/songs/week5a.mus.txt  (-> XA)
- tools_port/build_cr7.py ................... regenera todo desde el mod original (opcional)

## Cambios a archivos existentes
- stage.h/.c: StageId_Cr7; health drain tambien en CR7 (100 por nota, menos que Nocturnal)
- stagedef_disc1.h: entrada de CR7 (semana 5, cancion 1, BF vs Cristiano, sin GF)
- audio.h / audio_def.h: XA_Week5A + XA_Cr7 (duracion 88.9 s)
- menu.c: entrada en Freeplay
- Makefile.tim, funkin.xml: arcs, chart, XA y personaje en el disco
- iso/images/hud1.png/.tim: icono de Cristiano en el slot 8 (los demas iconos NO se tocaron)

## Notas
- Tu hud1.tim commiteado NO coincidia con hud1.png (tenia iconos mas nuevos en los slots 6 y 7), asi que
  el icono se agrego partiendo del .tim real. No regeneres hud1.tim desde hud1.png viejo.
- No portado: personaje "liricas" (8192x8192, no cabe en VRAM; sustituido por texto), esconder la barra de
  vida durante las letras, zooms con tween, middlescroll/fades finales, scripts movecam/noteMoveOnPress,
  video cr7.mp4 (el mod no lo usa), cambio BF->GF, entrada en Story Mode.
- El icono de Freeplay usa el de Dad (la hoja de iconos del menu es otra y no la toque).
- Sin probar en hardware/emulador: las herramientas de tu repo (chr, tim, arc, cht, psxavenc, xainterleave)
  procesaron todo bien y el codigo nuevo paso chequeo de sintaxis, pero no tengo el SDK para enlazar.
