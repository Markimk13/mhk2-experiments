"""The star behind the name of a medal, "*" in a text: written by sandbox/tools/star_font.py. Never edit it by hand."""
from base64 import b85decode

# width, first row, number of rows, runs (as KANA_GLYPHS)
STAR_GLYPH = (31, 9, 27, b85decode(
    "zyTxy@PGkC0q}4F1O*HQ1Oo720Tc%a3lstHPyz%67z_mj0`O222Pg{^@IV3t1vm@^1Ongz5)%{$NDCAb5&>WVbOmSybO9g%Bo!7Hh!++WBmoct1O@m=90ddd5CQ}R_&6*D"
    "1Ogxw1^5^&1r#s=6b1M!1rz~50Tcz;ECmz+U;z{bxGV(}0e}G{xC|r#paB%P3={#d0t5xP3<U%NumS`IxC{ye0<Z%F1~@E83<?ATuoMRvEDH(?NDCCO6bLK}1tbLvC=3*!"
    "0R#ms3M2z03M>T#0gwR{3koCy0RRC5Bnk@@0iXjk0|7t*12hA`0t5pAfB^#p0$>"))
