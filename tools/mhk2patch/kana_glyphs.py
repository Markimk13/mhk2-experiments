"""The kana of the Japanese texts as glyphs, written by sandbox/tools/kana_font.py --table (what the numbers mean: there). Never edit it by hand.

Drawn from the font Dela Gothic One, Copyright 2020 The Dela Gothic Project Authors (https://github.com/syakuzen/DelaGothic), under the
SIL Open Font License, Version 1.1. These glyphs are a modified version of it, under the same license: OFL.txt beside this file.
"""
from base64 import b85decode

# character: (width, first row, number of rows, runs: length - 1 in the high half, the pixels' number in the low half)
KANA_GLYPHS = {c: (w, y, h, b85decode(runs)) for c, w, y, h, runs in (
    ("あ", 35, 10, 27,
     "kOE`_K~e!=0`#N;KmmkB)B`{P6a`jDCU*-I13&>32KY!E6ar8b2KY!E6ar8b20S=i2z(R*P!t6m8wV&HD+&e&3py1P0#I}ZC<jCa2L)sTPy=KKC<g^L2N(wiGy`xF12hNN"
     "1tbH20yGBr2P6Yv0we`UET{`40YCvH23QOW6bBeANDCALKm!y8cn1Up7%T(@I1D5(0TcxoEJy|zECmDwI1B|8Fas0^7#tO790e2wI1CCDFcbwi2Ll3V3<e|yI1CCDFcbwi"
     "2NpOi2qgzN90e3G6a|<p6=)m_6az2=6nHEPBnC(<1r!1>0u%-~JPQRx2N*mBBtQWq3QP+HWCbh>3N!&w0yG5*1ylk6Bnkyo0dNA80w4l(0-yl`L<0d(10)jy@W27U"),
    ("い", 35, 11, 25,
     "Kv8fJ0uvMgumXew5d(y<q!W|_kO3402Q~^M0~7@p7z`u<fC3Z-I1CFE0|FEUND34KfC3Z;I1CCD0RRIO2RIA`6ajDp6gV6O6c7Ov1xO1N18@`tI2;rMAS4Gk3<VScPyrMM"
     "I1CFE69f_z21p7N0#E`J2RIB0Q~?wPNDL%U0u%>03<XpI0~7~13<VScKm!yw90gPY0Tc#E3lsuC6a_dOGz%0102BpC3?x7l1vnfe1`Guh00R_A3<VScFcbzz2NVVv3KS9)"
     "2RIB06ap|523Q6MC<_z=0Tc#E3={(}6b7ga1r!1l21pDA6fhJ8m>dff0~7@qJOva1AQT0N918^$6BIlP3I!AaAOjQ!SS$-P00R^Y3I$XFAOR!{7(5FFBm)5e0+a$k10)M9"
     "3k5U-AOS=Z0s&wFv;jZ?0|EiS0Rv<M0`QOl0wV$e@K6"),
    ("う", 35, 9, 28,
     "fD!QE1C%2Y5%2=^BohL#0~A&@q@V*7xEB@$Gy;$V1O@mA3<?whkOKq-oLC$M6rdCZn|u@lfB^#Z6)F@0U;zV!B{mgg0bl||1qK(W2L=T+0Z;=J1_$^k2L&Wh0u%@MSOpXU"
     "Kmim6D7<J36a!Ec1xyPX1yltGNDKuOP!t6m3kAeT3<?whKm!yC^hgW}6ahd2^b`d+910WxKmpVh1_wwSBwzw01~<qY3KRoy0~7`5ED9t6fCCf;xI79Z0+0bDcw7oJ0<Z%V"
     "2aF2}1w;bC0Tcy08Wm&%0pJ7F0|Ei?00NW)0s-()0Wu-*5C"),
    ("え", 35, 10, 27,
     "U;#ukA`$Q~1M~y~0^lSDHM9fJ6a{z}CKVI|&=dy9925h<0Tc!-m>d)XpaKIV3LAVV93%mN0mLN+C<i10fC3bSMh7?x6a#<(6bJYi3<VT`0Tc%K7z_#&0e}<+I4p=P3KRi="
     "6a{P-NGuBqBm#gG1q&J#Bn2oe3k5_0fCF>|21pA9L;?Yj15^bEXa^M}0}&Df0x$wp1_!tcgaQx&GzAApOjrhV0}ufuSS$+)1r!H32Q~`|6apXv6bC3g3Pc8o3<VT00Tcxo"
     "EDB@>cpMZ1KqM>+L;?X61$Z1313&^43JV1^0w4nv3VaI`0zd&|0|77rGzD4(6ai2JL;+v|#9#p=0+0a$1B3!_A>dI^"),
    ("お", 35, 10, 26,
     "fB|v=@NfZ?AtEyYfB^&aWCMU?2RH}B0bl_XMMwuG3k3uRC<_z<U;z{c$P5Yu2Ph0AU;z{c$P5Yu1}F>#6ai2H6b6V)3Iqi>3lsuS0Tc=>NK6X_6gUhN15g1JMK}x#WCsW="
     "1r%Up2RH{5MF$8B8wC^rPyqu(2S^8qL;-*S0~8172P6Z412p&u3nT$h0yG5&NNiXN6ap{;L<U$K3kn4!1qV0`6aydvGzNGK3v@UP1r#781qX->3v@UP1r#6y6b6_K3ls)7"
     "I2;8OAOR!?2rNhp3ls)u919c!Fai_>ECmDyC=3e}1z0Qv6aqjb3=0Jm2Pg~+Bq&S;Bv1kr1vCph3nWYn3N!&=WJNS3WC3skBm?v$0+0a%1Ofm8a{?qI0s(L"),
    ("か", 35, 10, 27,
     "PyvGh@Nff^0YD)#pd?ik0T2O%0$?E&1vm@}6cPcXKmk+*I1C1K78eTz6ag>;R0T)|bO$&K6ap{<6b3hFCk6!+1~?29126&<2lxsE1vm@^6fgl42KWpG1UL)|6agRs6b5KK"
     "NDK-D2Pg~+6ap|53LHor8wWTH3j_u@3={(}6eR>W3=1R%C=3e(1vm^8129xL3<@L$C=3e(1vm@^6fgla1t=T^BnBu93lumE3KUQQ6b2|9GzKUP3lumE3KRiA0~7}+3=1>{"
     "C=3e}2Pg~+6ahdaI1CCj1}F>*6bC2_3lst{0u%;F1vCdJ3=0$o2s{)5FeEq}2POwN3=0$sEE^O9AOjQzI1CE}cnk^@6;uNd0VFsa1q26J90imC5CaqiEC?JF1~@DWL=zGL"
     "FatCN3JVMh6a`!gBm$rTv>O@)Gy~890t55{@E`#Klmh|*@L&M|0TL1L5C"),
    ("き", 35, 9, 28,
     "@Gv3pkOC7_0|62v0dN6w1M~!70>l+2gaJ?kv{)7=3=0$iP!t6R_&5v;6ar8b1^8SG6axW36a}nE919v1Bm*!56a{KUNC$)<0ptY-NH+)!1r#6w6b1+QI6MjzAOREx>_{vd"
     "1r#6w6bf8x8U{!TR3HKLBnCJKL<2AbR0S3%76mj1I0qyHPy-|eC`>2^1_TB;3=1RzKmrs7I2;-qELbcB6aqj46i5sOL<I^93^*JGBmqDa1y}`y1qLVzBmqzq1!xBbbp{v="
     "3nX9z6bJYy3=0$kU;-2c_$Uku6asK01q%%L3<?whZ~-(03;YTckO5Q$8jC6g6tDvHRL}te1M~y|@DSl("),
    ("く", 35, 9, 29,
     "@DKtM0s-*A0#pM65%6FGv;zY05CJp>2Nnfn0q_De2S^MH3N!)W10)4VEDHrB1JD6921qOlGy>29GzT~=3k4(t0l)zRBn3z;3N!-H0yG9VEDJOP0l)zRBn1a3JOwlY&;c|C"
     "I4lY@0|DRz6a@!J3=0J`0`LG71$YKD0q_tc2WSTcGy?Dd0wfA}1~dZ!@B<_T3wQ=J0|DRyGzxeJ1vCQS0Rtoj3wQ@K0|DRyGzy3YGy>oOGzEwU1vCNR0yGL}911k>0W<|T"
     "JPI`M5Cb#^JPJeu@E`#+3JeQG0|D?*19Src@PGnD0|D@`0TcrP@bCe^"),
    ("け", 35, 10, 27,
     "@K9lp0&@aT0)zoz1C#;*GL!>gBt@hJHVOqK0YDT5I1CGv21o@Y0x$s-1~?206a{Bk2MZJeFaZ<>I1CCD2FM%~0x$s-2RIB06b8r~6ap{;6bCpA3KRy&925dD0u%>03<VSl"
     "Y)C8=0x$v;2RIA`6a^|Z1~?1~1r!1>0u)FL1(XFi3<@LyFai`v3<Z=0I1CCD0zd*3NDKu80|7u31vm@^6i@;bNDKu813&>31~?1_6i@;bNDKu80}v4cBnK!Q6a!EK6i5sO"
     "gatSp6a!EK6bCpA1#|{D910WyPy!SOI1B|OCI?s?1rz~L0Tc%~3<@L%cpM5817HCZ1~?1~Bn4P33nT$>6b3j93p6-93M2x66a`ERGzL5i3N!<d0~8u1L<I{96+{A{0`xQk"
     "0k8p7BLV?b0|M{>5pV$#5#R"),
    ("こ", 35, 11, 25,
     "U?CF2A`yTA1N3wQa08TebOK-`7AM#j3KRlh6b1M=925dz6b1N53={)k6b1N53={)k6b1ZT6a!!s1uPp%B}yv{6a!!+1@vSCVDzK{PyvJkfFTkS0$`-jAy5G%6&4Ex6arx)"
     "6Ep%q0Tc&F2J|#Q0Tc#U1=JNJKmim6cn4M|C=3e}0#GFQNDK-T0Z;=J2KYD(1r%TbBnk}p7z_mj18@Q)1q&>wJQM?f0yG5*3)~A71CRl9bz}pu0t56k0pI}w!y*Ad"),
    ("さ", 35, 9, 28,
     "@Gt@JumKViBm(eo0+azVBLPqW)FqSyP_!2)2c%FWhFC`!3<VTW0|W*5SPTUePy+-7_*e`D6i@>M1^5_D1r$&N6uej*D+Lr#0~9Ki2RIA`R8Ru+2RH^q0$>9)1qK%=7Zz9s"
     "Bm!^)BnS8y1|$Md0VD?~T$l_BBmqDJ6bC3AOH4={BmqDa1vm@~WCaQf92gu0BtQWa21o{^1qKHQ2Q&dN0Tc#E2L-eR7zzaxKmim6Xs0L~6a!Es_(%*36ar8K6bAS>3<?wi"
     "Pyr+g9Ox_x6aioYGzts+3k4K_0#p@>B{Tz&0Rr??0>A+R1H=;&0q`(E-~"),
    ("し", 35, 11, 25,
     "Fam@F@L&O?0`O1*6a_{F6aw&20u%>03=0$j@K6F2NDK-T0q{@)6i5sT6any10u)FL3KZ~Q0u)FL1r%@+zylOW3<VTm10(_gkOLG*3<VTW0aOD50bm0ZNDKuOPyrMLR09D("
     "0~AOM1r$&M6bA?f1vCRd0|W&~3<VTWBsdHT6azp51O-S81r#s=0~7@~3=0$jKm!B?NDKue6GR6n910WxKm!z52XqAoI2<HU0~BZn1~mo;NE`|j15g4K2lyBq3nT$h0Tc!J"
     "2rLB@0&oKq2iPnN1r!5-0wf9?cuWd30gwYE1qus{3koy?0k8s8WmE#-0R!X$0q_t35)(ud0s*i"),
    ("す", 35, 10, 27,
     "@BjmJ0+0by^kf1s^aMr)bO8_nG=(-;Mg<fC5CIeh_;?Hp6apX=2Kaak3lsq$6b5KqSX>Ge0U#6wybA|797_rm0U#6w8Z~qWC=3g90U!gE6&4i-C=3f^126(~1_zi73lsw~"
     "P%$J27(7@E3lsvt0u%-)3=1U&I1CFE0>A<kNCpG|1O+$@3lsvt0u%>02POwd3={*v0Tcxc$P5$%kO5Q$3rtuX6a$b0bOjm)1q25;925hP10)4>1qL`A3KRm60VD><91A3{"
     "0VD^QEDIz8zycHnXiN$u1K<M`27C(zGz0JfBsvvj0`L$5!~*a@17s5d0q}4!@K6"),
    ("せ", 35, 10, 27,
     "aB(03a=-$F0ssMo1F)n51C%2HKmigI1vUx=R0k*w22?Oq21o@|2RH^)0T2RI2S`_l3<?wh5CRkz_-G6Y6af$d6!?e?3KRhl0u-oBNK6V80T2QdcuXr7C>%8u0T2QdEJzFr"
     "1yltn98@3z6cq#oI1B}31t=Ue0|6icL<Kku1r!DcCI=`S6a!!bGzB;e1r!B%3=0$jZ~*`m1vm@^Bv>p36atVG1vm@^BnxZ`Bm)9~6a_d81tbLuD+&c<0dN!rNCxx-0&o-s"
     "Sf&>X1rz~r0~Gie925h90~81N2pkjxfB_^7_zVja0+0hF3;YWd0-!_%$`up=umki&0l)zR^aKL}@DPE("),
    ("そ", 35, 10, 26,
     "&`}~I6augV^i%?n0`w#m6atU~6qYwQ3={*90~Gie3<VUB0~Gie3<VUB0~9zcm>dce0e}M(TniT{Yzia;0YDK06blL!GzLry3I%j91C#{@2Pg&wv>*Xw1qKIbMkg2y3KSp#"
     "6b2XgSPTjjAOREx_!vwG3<?w=0Tc!}EJ(}>6fhJ9Tnh&%9198+q%af;9198sBnKD_3e*EI6ct1T2Ph2W0WgGE1#~4813&^K6BGuR2S^MG6ar8Y5CIeh=o|$UuoMO8925hv"
     "0~87jxEu=<0<Zxj1q;jy6av5kL={>kGy%{8^b`Z|009C6qyrLA"),
    ("た", 35, 10, 27,
     "U;%>x@Nff^0uuu800TrtWCGv<L<L9&R0H4w6eb5qCkPA$6ca=PU;-4#3<Z<|Py!U#1tdij15g4Kcsv*vSPTUePy!STSS%X{hztc3Py!Sc1~?20GzWML3KRiA0W<|T3<@*{"
     "2z(0^0Z;-Y1}Gc_Gz%;{Dii`>BsdHUL=~h0Py!SMI1CE(1Ore3BnK!Q1#|-vK>`6l0VD=E3=1R$1{xFs5fTG50U!Y+1vnf96etV|v;rUl6a`2O3ls%72Xqw_0w4nv1vnf9"
     "6b49F7z_#&0U!Y+1sEI)BnQY01r$I5BnB)r1;`8q1Ore3Bnu1$L<<a<925g!0u%)bBmyJ_3#=3aa8v;R14IRC1tbD+0W<<20`viZ0~7*K0t1v20iXe}QGf"),
    ("ち", 35, 10, 27,
     "umL0k5)tr_lmP%C5)%PX0RuE66czMP1C$3S2L`kOKm!zYSS2PG8x#RR0~GjJ3=0$jKmru_SPTmk0zd*32Z+oI6aqj26bl?kY%3}iBmzJIBqcZu3-kd{L<L9%6cr`~R09EE"
     "10)4#2Y3esBm-aqBnJ2>2P6VeBnD`VNDCALP$Wo93kpRCI1B|80YC#32N*mG1%x;Z3lsuC0Tc!d7z_%uI2;rLP$V1|qy+{z925dj0~7@mI9GTK3lsuS0YnD)90e2sU;{J-"
     "*enYqfD!`~xI79Z0-ypE3(N`yBm=Mk6a|_UL;}D8^b`XD-~!YG0s-(ak-z"),
    ("つ", 35, 11, 25,
     "fDs~d5&_Tw0u%HU0s(*n#5HsRU;<PH78i&Y1vCRt0u%)Y_&5e613&>32KZP9BmzJb1$bPD3nV}T6d3Gi3KRk`0u&1@3knr<1qN6Q6az2;6czLaNDKuOK$H_g10+Zc1r$I7"
     "Gy?(wkOLG*3<VTW5&^IQ0u%)}90e3m0g@9`1~?oP13&@v6b48P3lsuC0>l*t2Ur{h6ahd1Bv;5B3nX9z6b1MQECmz-a3lxVEDHq`1Aqb)2B=I5Gy#wl1-uIi1vCQzpaT><"
     "I~oOK0>A?F1Oo!#0mKsm0q_t3BSI1I00"),
    ("て", 35, 10, 26,
     "@IX;AU;$(FGy^~Z^u#~`B&BvI3knoK0Tc)LSPTjj0Wbj+2l!YF3KRh_0Tc)LYzh<sFaZ<?TxgsM6ag>+6bl?13I+uRC@c#K1%v@G0TdNf1{f>~qys<!ga#-a1vCR<U;-2)"
     "6a^?83M2yXKqLn!93%noKmim5I1CFE0`O1*6bCpA3KRkGPy!TK3M69`1F!=WSO>%cpaT?W2L^={1E2yF2j~n66ak<C6b0xE1r)#o6b1~q925h<0VD+rJZKyg1JD9Q1qus{"
     "6awG@1B6u+0`LF<0^|blKmihi0#E"),
    ("と", 35, 9, 27,
     "zya{E0TKfw1MqMHlmhTj0%R2=Z~+1n1OjjZ6a@ws7z_#&0WbjrWC36SBv=a+0|5d9lmT!96b48P1%w3#2MZJeZ~-J(3Pc442RIBA1Aqb)21o}K1qOHw1r&e*Bv==i3<?wh"
     "fC3Z-*gOjq0)PS(1*l953I!AbZ~`O+XiN(V1yllH0VD=UObZHh0|IaZ6a_du3I${X0s)W#6a_dO3kqZd0wEF;0Z;-I1~?20^dwLM6bDEK^dtd50u*S*7YhXxPy!SO_(%)|"
     "6i@*a1^7q|1q1_N0~7}MI1B{@17HCp1uV!s6a#PqGzAI^><bhFfB|%cWCNfA1N1}zzyT5?By%DGFa"),
    ("な", 35, 10, 27,
     "V1e*}0fYhp0s|Bi0uhh_1N3wQ0s&A1L<L7=1(X9YBqat&CJPD#1t<p=1w;WL6a}~p3j_vu3k4JbAQT0-3=0GYXdDF;FcbxtEDHoYI2;rMFcbwGNL&gO1sV%H3lst{BoziI"
     "90jxm3JVGp0WbqJ1t=VJMN~im10)703=4EP3<@*@Py!?<913(e3<@Lz0YCvH2PhmQ1qL@b3<?wj0YCvH1}Gc~6bGmVGy?%30~7@~90ddi7%X@O1vDT76bC3A3Iqly3>z1C"
     "3M2s#0Tcx&925sA3<UxK1ZW%u6agRu6b1+!3KU2M1Oo*)3>X|FFaZ<=91A1|s2mFj3=0$jKm!yTGzFL(3IqiV3KRiA0TdNP252k`Bo!23L<0gO1q*BnWCLIVGywntGzB^Z"
     "Gy^mOU;!inAOf@l009F81CRk=0s~|N0q~$P&;"),
    ("に", 35, 11, 25,
     "FamP|01*-sgaZLk1N5{|^aLeF6%<eu1vm@~Bo+sl3<?xL0Tc!}3=1R&xC{yuKmim6I1CCT2e=Fh6hHwK2RIB0BnKF*3KRh_0u%>03<@L*JbMfZ6ag>-6bCpA1tcZZ0Wbm-"
     "2RIA`^fUo50u)FL1%v|vAtDn2Kmrs<3<ZP(-~tp#3<XpL6a(M_6i5sO6a@wc2n-YhQ33-L126&<NDKuOI1JPRAOaLf3<VTO1;hd%0u%>03<VTe2UZsh3lsq$0u%>03<VSi"
     "*bE930U!Ys2RIB06b0A}3KRh#0Tc!}3<@L%$P5Y;KokWSEDJOX9B4cW6hIUOJR3v>3!DoD6hH$M1=K}kKmwE!1LOiw0|YZ70U!YagAx%S"),
    ("ぬ", 35, 9, 27,
     "-~tm8A@D!}5)%T10`LL@^aS7mq!<?p1r!0$0u%)n7c@8w1tbFjumKbXI28s5NCrd#paB#H=m!NP0+0a|1^5UCBm#f~6a_d8SPWPSBya;11vo4RC@fe76ar8IBnLPQ3j_ry"
     "3=0$oI13a5Py-YOSPTROC=3cD2Pg~$6hHwK1$YGp7#sy81}F>)6ag>-6bBd_cnk|P1t<&)6ap|LC=3e*cm@<DC=3e}0x%Q>C=3Mz2Y3f)3=0$jAORExC=3Mz1$Z223nT#$"
     "0Tc!}1r&HZNDCwa5CIehI0pp=cnky*1vm@}6apX=1&AC-1OoyEC>#Y80U#uJECx6?7%UV6Fai_?SS$qu26!AB6az2;Bnn&$1tbedEDAINKmsHM3mgjyR0~WC1w;W*0;B^p"
     "1sVlpZ~=4z5CfC~0RjP#0Rj^O0YCv0Gy?)~"),
    ("ね", 35, 9, 28,
     "fMM{E0)zqZaHJ41;2{(RHVPyIR09H#0aOM!3<b0TaAXEJ3^WB62L=T+0$>ycHU~%)1_x*bBmqzq2ABt^1|(1v2KZ<N6aqjL2FN^E3?x7l3M_a$D@Y6l6ag?KH3vv63N!^c"
     "3=0$jFauNvI2;QFR0cQ<6az2;12hIW91C;>I1Cg6Fab0NNDK=^1qKHO2RIA`1Op%eBn1ap3=1R$2Z#&>1Op%g6a{z;3ls$yELaQ_10Vww2Y3t%6c`*E2S^Mg0T2Qd26zk$"
     "1O_Mz1ONjEI1CCD0w5$93`h(M1O_Mv1OWpFI1CCD0U!eu2OI}D3=0GWxC{yu0U!bt3JeMa2Pg~+6o@<p6fgl48Waa83=0$m3`i^r1q&1dKvWAn3p5H$3k5_2Km$ZtR5fG*"
     "Kmx=AlmjFIPyz!119Srb0Rj^w0|F2e0ibd4AO"),
    ("の", 35, 10, 27,
     "zySh70uk^~0RyB10`L$41M~vm0z?J}NCyT5Gy?&!0yGAw2L?0&kOCwI=m!NP0dN8&2AB+J1r!5d0VD<}97rr^1r!2M0~7`*918^oC>#U@2S^JfKmjBu910W$C=3fE2RIB0"
     "6ap{;6b2{^3nT_83=1R$NDCALFas1Q90eo?C=3cTNDLGMFcbwS95e?g3<Weu3<VS*0Tc!(95g5#L`Vz;6d(Z<2RI8P1t<&)L^vD;6d(Z<2S_9aC=3cT1vnfO10Vqu2S^4L"
     "C>#Ye1~?206apXt6b7gqGzK^v1rz}=B)A6@1qV1B3lsxD0~7{$EC>f!EF=Oz0VD@lEENYxECmz;U;`uyTnhyx2N*01G=Kv%It5e<918_B0gwWe6BGps1vCS|0RvP60uXcp"
     "@BlGD0W<>w@W25A0l)"),
    ("は", 35, 11, 26,
     "AOV8`Km&9GfCH2=1C#?2P$Wf^Rzw3Z0Tc!}3<ZP-NK`NZ6b3j91q21?3<VT00u%=*925rV3<VT00u%=*925rV3<VT00u%=*925rV3<VT00u(q53ls`mNK6G3Fas1g3=1S>"
     "2Phm=Fas1g3=5P8C>%rsFas1g3=5P8C>#_M0zd-<1vm@~R0SpnI1D5M0zd-<1vm@~Bn1bkL<2Ab1O+$@3ls$?9C!x?1tb9=0~9z63lu0kcpL>30U!euI1CE}1~>}?00ReD"
     "93(IT6i5sN1~>-<0s{wF3=0$kFai_@I1B^^NGCWv3KRk`0u%>03<U(J918^t1rz}=0Tc!}3<?AV40tRBGy_l+1xyMg3VaI%L;_GGIu%3(8XF1)WC2hE^kfkN0bl`y0s#U8"
     "WCH@w5uib^"),
    ("ひ", 35, 10, 27,
     "&;bGyAtDn51E4Vy6Z8Ub1N2k{BwzxR1r`SjBnB543<VScPy!StCs+(521pAePy!SOs0<1e1y}_X0|77r6bHBqBv=PD10Vqu1}s=SBxnZ(Bmxit6bc**2RJMX3M2<;3<?wi"
     "AQTlOC>#p~L<d+L3KRh#R0kLw3S<XZ93(ITGzKUP3nT*(6bCpg3lsxD0Tcx|3<VSd5CIeiI1C#K6ahd26bCpABp?A42RIA`G*AN+NDLGMAOaKzI1CCT15g751xO4O10n+y"
     "2RIB0BmqzZ1O-?HbVv*e6aioZ6j%oZR0lX51r%@s6b5)VSPTmk18@N(_y`;Y6as()6b0xU3M7yLBn1l$h&&1;0-ymj3JaVI1tbE%0aOJV8yW>f0`LOl0|D?L0t1u-0q}rP"
     "-~"),
    ("ふ", 36, 10, 27,
     "a03(*5)tr_0<<Gy0k8uU1@trnkO340C>JIrqyc~e6b9%g3k4JbfCCixC=3M@kQ4<R_y`OI6o3IV6$c2M7%UV6fB{qn7z-2?DjNqZ6a#<)Bn1aZ1%wO*Bm#f|Bn1ap22=(I"
     "2nr+tkO4FYXa*z)C=4V4kO4$^2NVT33KRp70~7}+EJz0w2Pg~$6ajDo6a^?83Iqm73j_r?3KRlh0VD?~90e2wI1B{@2Ph0APyr+cI1CCj1}F>)1O_M!3KRh_0VD-j1vCaI"
     "3=0GWI13a4AOR!=I2;HE76k?eC>#_x3={((0~7@~918>ocnk{^I1B|8AOj=?C>#X@251}#6bA?_3KRhl0RuD#90e2wNGuB^3oHu?6ap{;Gz$teTnh>`1qua30#E~VMbrau"
     "12hAq0s}My5&@6{6aoMO6EqV7AQA!a5%7="),
    ("へ", 36, 13, 21,
     "umUs!@UQ`N0`PzWG!--h@L&QY1vmyI0|D?L0RtokSO+u$@Bjid26zVrBm)7!0yG5&s0B0vkO4#nI4o!fL;`REBnAgKEE;$QL;?Xo0u%;F918^$1$YMqL<0dJ0Tc!}91Bzj"
     "cn1bV0U#6w7%U4U12hJh3M2v`0~81>3M2y%10)4_90e2sAOaK%3=0J$126(K3s?*b6az2<6blM80#E@o1q?V03KRk`0b~Jy12hT@2pk0zKmkMoumUs%3mg;!Py-YL0pJ5P"
     "1qu`bU=r{U0RvP4@W25BH1O~N69F&"),
    ("ほ", 35, 10, 27,
     "@DRap0(0~v0YC%vv;#mSMHCf=7bXe?6hIUOI1CB|2Ive06fgl41~?1_1P15~1r#s=6b3j91q22h2rNiU1r#s=6bC3A6bc&$8wv&oC>$yU6fgo52Phm=1_cBI1~>;)Fai_@"
     "C>#_81_u}h6$VHJ1_~4dFai_@C=3e}2j~nG126&<I1CFE2j~nG126&<I1CFE1zcD>6az2<6gUhEGzvQxC>#qK6az2<6gUhElm;ja3q%7j0u(q53q%DL2L=Z?2Sfuf0u(qL"
     "Bn1ZuENBKq0w4ku2RIBA1}H3u3k4JcAOaKzI1Cgx3<VJeSR4fu0U!Ys2RIBBNCg7{1}Gc|925gE0Tc!}3<U&O7dRXX3=0$jKokWy3<?AV40tRG1QiqkKokW`3ls$lj0#jx"
     "0~8uHL<Jff8e{@c0`z1O0|IaZWCH>L0t0jd0l)#UQJ?"),
    ("ま", 35, 10, 27,
     "zySkf0|D>@G$W(~Gy{MFlvRWRZ~_!{21o`~6a#Pq6!<s{6a#Pq6!<6{6a#Pr6l_?06axWJ10;0@I1CC^G*Gk!NClJuKokY|SPTjj0YDT5_*e`I6ahdK1$<bH3KUQj1v)zy"
     "I1EcF1r$&Nqy;z(1(Z+$R0TE%NCkufU;`uuxCRAO0&oEo1t>h21_eX{Py-YPC=3e(0t5z_2L&_%Km!y=1_T2H1~?2@3=0Jm0zd;4SSAN392+<c3nT$R0u%<g925l%2pk0z"
     "0#E@Y3z!@WGztt0Bya;H3akZ06%+!112hF1I|>CP0|G<?paSFp00A@sumJ)Clmb8k0|D>=aqs"),
    ("み", 35, 10, 27,
     "Fah!c0r2!B0uitQ^mG#eU;z{cxC{!E0Z;)H2Dl6g6eblU0$>ydxC{yu2Pg~+6arur3T#LW1r!G;3=0$jU=#%^MK}xv6bC2_3lsuilm$oy6bC2_3lsui0z?G{2WSTt2Pg~+"
     "6aruaBn1cf7z-o=Km#NP_&5gzBmy7-BnKEQNGym93KRk$0~7`rED8k&C>$Gj3=0$i5CIegC=3e)6bBd_3M2+t3<?wh5CRkiC=3M@1t=T^BnBuP2n-4oAOaKzI0Y037#s^U"
     "I2;QM1r#6x6bCpbC>#YO1}Gc~1O*fWAOaKyh#U$e1vnf;10Vqu1$Z0^Bn1a39127NFas0@3@AJbBn3De3nT&q0zd&I1q(b21tba_7%T-81AqcV6=Vep3oHdBpaJv+3N!)0"
     "0uvMy0RRC419SoKpaKIV0|D^h5}*"),
    ("む", 35, 10, 27,
     "paOFN@Nfc@0U!Yq0gxgg1C%2~0dRx`I1C1q17HG#21o@o6$S?d6ar8I6b5HV7YhtX3nWkh6b9HF1~?1_6aqj26b9HF1O_+@6azp36b6`F6gUh86ag>+6bej8ObZkS2rLT}"
     "126$}1vm@^R0S*>Bmpo3WCb`31!M;WQ~@voBn3A(3<VSe6b2UsL<2x128av=1OosR1~?1_6hHzL1{f?z3<U%O02Br|3<?whFas1Q3<U%RI1B{@0{|2TI1CCD0WcH=C=3(@"
     "I1B|u1~?1~6ag?41t<&y0tHA0L<Tqv3KRh_6b3jH1z1K%3<?whFcbwi2L=b|90e3W0~Gj3919c!Kmrs7C_Jbv3nT(iBnmtV1q!?hBm-aqBn27;G!<$EGy?%}0`z19paBCk"
     "0|5d9lmh|*;1OU^um"),
    ("め", 35, 9, 28,
     "z!4w;0s-)F0Rkif00Bf365s*@WB~(&1Hb}Q1ymLVL;<ig1qTQQL<J}u1r)#o6gUS31}8`iBmuAj6bIM`Gy;$TBnJ2eBm#f~BnLPgs0JhfU;`8dNGu1a1{4EO0wf1W3=0$n"
     "C>%%(1rz~5BnM~<6bBd_3kFCF6az2;6a^R@NCX8a925pP3<VT00~7}s90dm`2Phm06a_d83KRh#6a^>@3j_sd90e2wI1CFE0T2Nc1}F>)6j&SzBn3DO3lsqm0Tc!(3<?wm"
     "NE|c;I1CCD0T2Nc1~>*31~?oFGzK^f3KRhl0Tc#E7gz^01vnf96fhJ8m>dWPCI?6i3lsw|0~7~%EC+}j1r!1>0u%*kECmDxSS$)8P$UIx3k4(x7)%Nz0#E@o3M&c)L<&3$"
     "3N!+60i**Y3KdiWkO2c^0|Ed8gaZN40U`k~0Yn1=0r0R9&;"),
    ("も", 35, 10, 26,
     "PyvGi@IWD?LEr;KWpuy+R0c=~bOQpQ0Tea|NCyQr3Pb_{Z~+tt*bEC~0|Eg+0Tc(=3=1R$WC0)n6bl?!Yzrg@2nGd2AOREw8V5)WJ1QgxI12?7AOTbdI1B}Z2RIA`6fgr6"
     "B?m|aBqbyVI1B|8Fai_@$P5Z3I2;88126&<2gnQxBsd%t126&<2gnQx6a_d83lst{0u&1jNPG$u1~?1~6ap{;Bo#;u8YMIbC>#Y80WbkXNDOoZI2<HU0RjUQSO!!D2Phm0"
     "6asJp6bD#WI2;Qk0dN5n1?VgV6atU~6b8sF1tg#WBnk|8JPQRR0k8rj1qzG{1vCNB0z?%m6+{C8@BstF0|M|c0RjVL0|Eh{"),
    ("や", 35, 10, 27,
     "P$3c{0RRF6bOEpelmV0jpaG-<Bqat4B%lEl1qLSw3q%Dt3<VScpcDm23{*%4Bm)6}0~A;VBn1XY2Sfr;0s|xmNEfIF1tbD614IV+I0hsEAS49_2Z(G~3KRn%0~7~%OdA>t"
     "2S^MB6d(Z<1$Yb#3I${bI1CCD0U#uJ3<`t>I1CFE0U!bt3mjMr6a`cUI1CFE0U!Ys3JeMb2RIBAC^tA93KRh_R0cQ<1q26}93(&kL<Kku3IqmtED96@Kmt@q3j_sNJPITM"
     "P!RwE6bCpA6nqN>Bm$5D6b3j91r$|80<aVXNDHI`0l)(k2RICL0|Eiy0u%-~3<?wi@L&`LObZkP@L&TJD;fnP@L&Rz1MqNk69MpW0TU7d@E`"),
    ("ゆ", 35, 10, 27,
     "&~flk5ds600pJo7^aKL|paY}^M^pm=fJ6lb3N!{t2L=U10$>3Y1}F>*Bn1bE2L&VoPy!SOI0pm;2gn8_0YCy22Y3v~1{4E80~BaH2RIx^3<VSdFas1wEDHq`I1Cj?3lsw|"
     "0|W&~911iCC=3Mz1vm@^6fgq>1vnfEL<T4f1r#_83KRh#6a_d83nT{x1O_M!1r!G;3=0$iAQS~S3<?wl7zG9>3<?wnC=3e}0w5FxI1CCD2WSih6bC2_3lsq$0|W&)3<?AX"
     "hz11)I1CCD0U!euI1CB|2Iw3G6fgr6I1CFE2FM%>6az2<6bDEo2dFFs6ap{;6bmdE76&*SC`<(u13&>33JVGa1P54r3koy=P;>_vJPV`&U;}hK3k8${fB^#p0|Eg96a@+e"
     "L_-1r@DOwZ0`PzVGy?(w@UQ^_0q{T"),
    ("よ", 35, 10, 27,
     "zyX8-@NlH?a1;eb1r+db6b3j93WNgi6b48JlmXxr21o~W6awHB2Dl6h6awHB2Dl6h6awHB2Dl6h6awHB1~`lh6as(&0uwX_I1CGF1r!2c0RwafI1CDu0Z;-&MFuzw3WNes"
     "0VD+mxCTT60e}M(2G|D%1yll10Tcx|JeUUtQ~@vo6bCpA3mOIos0Rfk126&<NDLGM1O~Va3lsw|0u)#UBnBufSPTjj0x$v;2gnQy1O*Ey90e2sFaZ<=xEuu}3JeGw6a!EL"
     "6a@@;EDBT#3<?wiPysXwj0z+JG!+y9U;#u08XF1)Gy)I;L<5im!~!q@10({V0RjVb0s&wG0|M|t@E`"),
    ("ら", 35, 10, 27,
     "U;<MzA@DE(^aBzB&;k?{^b`XEkOCA3SSJ=0bOV3_6!-@Q6(oQI6fEcr3lsxz0wlah90e2sU;&gR8VfuK3=0$kZ~_!1#03fq3<?wia3m-k^b~Lc6a_d36a@wcSO*3~a3lvv"
     "2gn8_15g7L2KYz^Bmpo1Bxsyi3KRn{0wf9yC@c#K6*L6~NDKuOFabmgEDHsc1~?1~6ag>+14If1v<5f~3lsrB0~95+1qMhA3lsrB0TcyDXLuY66ai2J6bJYi91A310u%=L"
     "JOva2U;z{b$V>|)1Aqe*><bD7Gy#AD6a}gkR0E&_^fUtjzyjn00s-(qVekL"),
    ("り", 35, 10, 27,
     "Kmjr{0q}670uwX?0s+7R^h5&zpaK*ZC=3NeHADlD0~AOM1r!DcSO*0p1Aqe*SQV%TBm;011^74zBm!U*1!!z&3nX9^21qOm1vCa&3<VScKmim6NE`)pSPK*bKmim6NDK-j"
     "BP0e$3={)E0Tc!}93%oD0Tc#E3<VTG0Tc!}925gU6b48P1r$I56b3jP6ap{;6b3jP1r$I56bf7v0uTWMBnLPg6a!Ec1sWwZ14IT$3=0$kQ1k@{NE`(e0Z;?91qKIL91A3H"
     "10)4D7l<4SBm!^&GzYjW3nT-O0Rtolh&&23zyl;$ObZ1h0|C$j6b5Vy3Pc0&03<pEWCH>45CXIU0q`&ZWD^1b@PIM!Fa"),
    ("る", 35, 10, 27,
     "Kmqbn0ig7BkOA~`0e}G%2lyBZ6a#<(6bJYi3?zU76bJY$3KRiw0Tc^dcsvRP6asJolm$2}3kpO5fP@AIC>#p~L<0eU0Ruz@251Ik0|8(G14IP}m=_jA0YCvn2KX2UGyyOI"
     "6a@!ZjA#WE126#;1~@z$S_@bV1rz}=6a^S83ksA42S^JP0x%Q>JPI@wWCchJ6az2=6dVd91q&P~2L&`Z90ddeFas0|1tbRu3@bPX1r#_O6az2<R0bFf1r!BH7APDF6ap{;"
     "R5%7C26!w56ahd36ay3o=qv>k17HCF0TcxcxGW0=Bms~E6a@<`C|nB)Gy$LiGzAI^Tnh>XL;=771M~y}@Bje=v;zY0Pyqr%5&^I"),
    ("れ", 36, 9, 28,
     "kYVtk0fYnafTRKt0TL155flYB8Wa;`0+0bz1~?20v;%+xR0cQ<3N!@<7X}3+18@TrHU~%s1O*0Y2P6St0|W(_7nlna17HIL1^8GD1r%Td1O>P}SPTUeU;_jN9EdCm6$dyB"
     "1r%Td6dY(Q3N!{d3<VTm14IQ#90f!MC>#X@17HF~2S^MBBm)!%C>#_6U;-osXbc4u5fla}925dj10)7`3<U%O00I;TC=3e}0zd;K28av=1Oos96bC2_3p4`(5F`hf3<U%O"
     "00R_A2Sfu90~7`*3|I^W1OosA6j&8B5CJ3@99Rqm1OosA1O;de3KRk$0~7`v3j_x^3<U%O00RUCSR4fuFaZ<=3=0$oI1B{@0{{aQSPTmk13&{53M2<O3<U%O00I;S3^)u5"
     "6aqj3R0~W61Oos8Bn1mR1rz~LR9XcT5CTLcBwz!?10Vr}18@NX00V>pKmh_1Bm)7kaqu7"),
    ("ろ", 35, 10, 26,
     "Kmqbn0ig7BkOA~`0e}G%2lyBZ6as(&6bJYi3={)^0Tc)L2pk0zfB_T>d`L_S1rz~r0Tfjv1t=^F3I#L)Z~>GB2RH^~0)PQz1qNsa6+{DI0b~XT$Oi=^15iW;2lyBVBmzJr"
     "2Z&5~3nV}T6j*E<99Rqr6ag>-6bBeQ3kn5f1qV0`3lst{0TcxYED8mr1vnfO0zf1j2h;^P925dT0u%}b1O*1A21pDG6aqj2L<aZ>90e2sP(%gz91A310Yum=3M2xM0u%>`"
     "ObZ1h1E2vE3#<zY1vCS&0Td-l6?6g6^aKL|@BtHq69NIC"),
    ("わ", 35, 10, 27,
     "Z~}t?@L&Oy1MpA*0u)sw12h8y0k8u^2RIA`lmh{P0#pY$3^WA>6+{7W0~9t`1qKIL1~dX-0~Gj31tbAb0~GjJ1{4EO0~DBCSPTUe0YC#39B3>GB?edv6azp56dYI_3RDG1"
     "3<VTG0z?Hk3=4DzI1CCD0WbkX2RIB16ax?e6b3j93lst{0we_oNDK=U0T2Nc1~?206apXvBn4;;3lsqm0Tc!}3=0$j5CbFzcnk{^6Ep@m3=0$j5F`eO3=4DzI1CCD0T2Te"
     "28av`6g37&90e2s5CJ3y2pmWZ3j_y<919c!Fai_?90~?F3=0GWcq|1J0zf1T3j_r?3=0%kJOw0B0u%}q1vm@~6bEbyGyzZnR7?vL3M>l>1w;XGR9dtH0e}MZL;?Y@A(SH$"
     "5%3^!@DK"),
    ("を", 35, 10, 27,
     "zypK=5Fvm9^ppW$v^Eul0#E@Ig$7s^HVPC1U=#)TI1CFE0$>yc_&5v;6arur1^7%06axZK6a^euybB6613&{r1~?1~CDZ{h0z?N$1*8QA3I!AaFab0NC@e?@B?bp53<?x5"
     "0we_o7(5FH$P5Y;AOa)>C@cyj1-J|f6d)u9C@cje1!!yv6d)uA7%T-81qWyx3n~>P0T2Nc1qdt!6a^?8C@h390~7}w1r!A+9199O3v>Z60Tcxc1td5O3ltTkPy-YSBn3zY"
     "locdU0#pT9S2zp{6a!#n_zVgZ0$>9a6BGsv*bD^}fD!-!Bn1oH6a&BlG!+VKIurxY0rVsS@B#zm1MonxU;"),
    ("ん", 35, 9, 28,
     "kTLMk0#qXc0q|h70q{Tp6a^*~Gy?EI0~7~190e2s@Gt=s1vnfE6a(-;0u%-~93%noKqNRE3KRqIKmim5I2<Ga@IV6;2Phm0Bm)BQFeEq}WDyeqzyTBnNC(6NA^~6n6bDEL"
     "1_u}i1+)QB6a}~p1tbO)L;^qp6b3jPSPTm!I1CFE0zd;42PiBH2RIB1BsdHU6aqjL1vm@~BnK!A3KRu63<?whFai_?C>#nT2Pg~$6bC3A1rz}=0~7}+95e?w1q22-93(&#"
     "1vm@~GzXX*3KRk`0u%-~3=1@v91A1?Fas0^I1CCj2Y4(66aqjbI2;8u1z0Q#1r!570TcyX6ayp$Yzj01Kmk-G6aoP>1u6wJ0|8*90RRD{0)PP`BP0VL0RmJ50s-)_A+P"),
    ("ぁ", 35, 14, 23,
     "P(cG!15zUbpab+|0)PQ@CIz$ufB_T*M>t0)3=0$jfB_T+_y`OO6atVG1}rGN3lsv76a^~>7#u1V3mPR90+3_}7zZ>32L)6CkOEW(C<Zqu1tbHo0YnF=2L&VopaUcZC@eS("
     "I0ht;0wf1G3=0$(95@UG6as)G2M7!}2LuHO918>nC<_z=Z~_zt2pkIsC<h1}3ls(@3={)!0~9C=0tHA63nT^@925g^0|W&q2NftB2nG}eC>#_6a03JdXe<i_21pzV6asJq"
     "6bCpw3M2;@EDIz7Z~_zsTna=5JPITOkOL$N3kn5v8U-{1paGNv0RnUb&;wKg0U%TY0q_7ZU=jha"),
    ("ぃ", 35, 15, 22,
     "U_v1v0TKfw0pJ3J0)*i76%+!%0Tcx%3kpOAC<`RO0u%=*3<?wi6a_d66augV6et`86aWJh2Ph0Aup}rP6ax|z1vm;60-zKHC=3g9I1D6^0Tc!(3<`7xC=3M@0e}J&2Pg~$"
     "bOksI6as((6bBd_1tbL&0~9z6B!B}HI1D5U3KRnr2Pg~$6ajDp6i5^Y2n$38C=3b|0&oKqNEa9kL<Kku6a#Pr6nGp8GzAze1r%@t6lg33L_7-x6aioY6b3jf3k4(t6dDCY"
     "Z~-I>JPQRh0Rn^qfC3~18U-{10RRC+0|EiC1B3!F0TKc500ILv0|M~CA@E="),
    ("ぅ", 35, 13, 24,
     "kRkBU0)!(H0q`L76axa#0TcyBC4>UN0Tc(A7ZwE+0>A+j3v5^n3KRms0u%~sYy}hnpaB8{#1$GOpaFChMioQ@paLWX76+&Y1tbHI0u%@M2nQqqfB_T+7_3MO6a$bH1w0E1"
     "6*L6~I1B|8kOLG93I(JGC=3b|kOTAw7#s=|kOJfeC>#Y8pfpw|NE{0k1E2vU2B<6xBmuAiBzQ~;Bm>X`6b6h73N!=Y0Tcx+8yW>v0`LF>)B*wU5CN0}0s-()0wW?3@B"),
    ("ぇ", 35, 14, 23,
     "fCEG$A`$Q~0rUg#00I;R1|^gN@B$Qg7ZwE+0`LPA444cH6avr!G<+xw3lsyu0hA>M2N(t<0k8oSRaOTW3<?whumKbX*bEC40<ZxT1~?3OEEEI46b4)eI4lba6a&B%1sWA3"
     "C>#p~Gy}i`WCaH}1w;Z70+0h#251%qbZ`SS1qT>RNCjj8U;`8eI4lba6*vYZ3M2tw0u%-qEDHrR2Ur{w18@Np1uP2%R0mib6a#<*6blRrGy?(@1#Alx0)PP&1w;W5Bn1jf"
     "3KRj5R01#ov;mL;Bm)6Z0Rw~suo3~F0YVW_"),
    ("ぉ", 35, 14, 23,
     "kO5)=@L&-Fgflb(zytI|0iXd?2Pg(aH53A%0Tc!&XbcJj2N(<#1E2vE2bc^B1O^xk1r!000Tc@yI7|uz1sDtp6atU|6blRs2Phm18U+*>3=0$kkO5Q&C<jyrEEEHvR0k*r"
     "1qL@51vH=m0s|xmxCbNyumUs(I7~PTB#;6`2Pix%2Pg~*6ajDpGzLfv3k5_57z_&(0$>6p1qWCR3seOd925g!0u%)(3^)u66g3AJ925d@BnK=w3=0$oNE`|j0&oHp1snwg"
     "2N(<s6b2|P3nT%60~8Ad6bmd16b4KRBm<BFR7w;DDg`tHu=GR&zycH#!~+5W;1LjE03pB"),
    ("っ", 35, 13, 23,
     "&~flU0TKhG0|EiS0t56k0|Af&bQLBi76n8CfFu<L2iOJ$Bm!_01^74yBmrOp6!=IA6a!!a6bC4rXbc4u0Z;)H222}j2UrUf0$>yc3=0Ycqz6b06a!%N6a_dO6a!!blmk=+"
     "I2;rMU;*?62RIB16aruYv;`IiNE`|j0bl_nN4OjdB!B`G1?VgV6atVW2e>Q?1tg#X6b6V)3N!(*6a}mc1vCQzzylO4D;gD40^kGm0`LF<v;zVG@Gt@sLJ{x)"),
    ("ゃ", 35, 14, 23,
     "U=b2C00LwK@B{P|0?-1q6&4B<0?+~!1{Vkn1vCaI3?u@;0Tcx|1~dgY1vCMW0s|yC2L%=fNCyTq0dN9D_y`3ga03(t1_wxdNCgxEU;-2dSS$+)H3m2f6a#P+1y~FVbO$I5"
     "1r%@t6blSU3v>q<90e3`0u%}h1qUb$6c;uq925g^0Yn8T3<U%SXdDX^0)SK~3<?AWNIWC~fC5AZC=3JzYzrg<zyTBnC=3Mz1v&*p;1mTY3<{J3@B<VFC<}B00q_6<6b3v6"
     "6ao?OP!t6$3k4Jc@NfeZ1ylm?Z~}w@@PGpp0}>JN"),
    ("ゅ", 35, 14, 23,
     "&;e2b@K6B~1B3$s@Bst#6avr#ls5)c0k9MW76%J7NEZe)0+0a|1}Fy<2ABmT0e}G%1~>-@95@U}1{4E;0u%>0EDHxH95@UG6ajDo6bC3A3k4Jh7z_mj2Pg{^18@QqC>#qk"
     "1{e$q1O+GzBya*0C>$gO1O^xk3KS>|1r%@s6etV}6a@$c1{e$q6etV|6mS9*C=3e}Xa*E03<?x*0u(3=3j_yf1_cKg90e3`0u%=r3=0GWs2mFv18@Qq2RIZ3h%5yZ0&oEo"
     "3M>c}1{jP5B#;yZ3IzlOI4nyFGy#wUR0TW>1%v^h0%Qsc3I&7%0l)$S0ugirG6C>F0z?A>@UQ{{0s-(K"),
    ("ょ", 35, 14, 23,
     "&;w)x@PGn@0q}4F6a^*)6azv5@DKtN2N(<sgaPmX0u%=*2ZRFf00I;Thztu90`LF=6bFb53lswI00I;TC~ON90>A+h6BGv+d<zr;paBD92N(<sgaVKPga;T53xolH0VD+m"
     "2Y3f$0s)W%6b2Y9Xa)sT0)PP&1t>g-1_d+%Z~+tsC=3My0R)%}1r!5t0Tc%~1q1>FC@eS(3lsuy0Tc#ECm0+G1q%!a90e2sfFuWa91A1`3mhbn0wfE33seOP6at_FBn1i!"
     "EDH)G6I21P1GEDW0z}XO1B3!V0~7)95kdj*00"),
    ("ア", 35, 11, 25,
     "AOiD)0bm03qybO^6!ldk15g7L_-F+b0zd;4_-G3x0Wbp;_;?Bw126*={0wLeBmy7<6#5DV2S^MH6aydv^fU!H910WyAOWNWRul&~93)U-0u%;F2LuK<910WyzylNqSO+*9"
     "3nah+B)A*}6ar8&5(6X#I4n3E3KRoS1B3-Q90~*n7#s>D0YCzD1qMhQBnBJ{Bmz(ZBnBsF911iF3nT+@BnOBb3xorJ0u%*kEDIzOGy|X{NIVK80}uif1F!-V2MA0GGz0J;"
     "0Tcx+3k5_1@IWL5WCH>4Py%!U0q}4E0~8Yi0q|e"),
    ("イ", 35, 10, 26,
     "@L&T30|D^R12h8y@Sp>90s-(~10)v(L<8_J0yGCG2L?0(@Bsou2S^+R6az3(A`?^vSR4x^0U!h91qWCh3nT&{0<;AN2Y4I{Bm*!36a`nfED9t8P$c*WECnP3U;`8f=o|_("
     "18@Qq2j~n7Gy;GD6b3j<SPTmk1F#eYTpJch3=0$juoMLfB}4^C3=0$jumhw8NDK=U0<Zx@BLV{i1xO4F6avr@Py+-7NDK=U0`O1+1O-S83lswIPy+-7NDK=U0`O1+1O-S8"
     "3lswIPy+-7TniKe@K6I3WfTJNPy(a@@L&Uk0+0"),
    ("ウ", 35, 10, 27,
     "paGKt@L&U^0nl?KWh6rZU;>l{SO;_iU;`9&2540z0#E}41^8G8BmqDJ1O@nL1|$J60|W*5cm)&#FarbyNW5qa1rz}w0|W&~3=5hD2RIxB6fgq>1xO49qz5=06az2=1O-S8"
     "1*Av}3lst{0|W&~3<VTHBnCJf1rz}=0|W(J1r#6w10+Zc3lsxD0~A#x0RjUw2RIxB6aqj3^aTev91A311H=UeNGv1*U;;En76)i71r!5t0VL=w1tbB00~7_gJOv~Hpd<%~"
     "JPI@cumThXNL&g9Gy%{gYzqnnL<8^w6bcI(6=VYe@BjhC0s-(a17rgd0q}4^@K6"),
    ("エ", 35, 12, 23,
     "Faq;~0$>94qykU_6!m2k0#E}K_(&WS0#E}K_(&WS0#E}K_(&WS0#E}KY*?HW0#E}KYX?XidlUjt1C$3i3=5P3Pyv(&I1CGv0bpSR6bCpA3lsuTfMEg@2RIB16aryT0i*{w"
     "3=5<IFax9qNC%_?FarbyhG=#Q6az2=1O@nb3<U%OFarby_;?Hj1OqSw1O@nb3<U%OFarby{EP(z126*w1^S8<126;h!~-w^^uz&B@u4s"),
    ("オ", 35, 10, 26,
     "@Gz0^Z~>G7U;*Q_0#Ni61y?izFah)w1y}_n126#;2KZ<U6az2;6bATc3={(}0Tc%KXbcnsFaZ<>_-G6i126#;3hY=c6az2;6qN=GH3mow6%+$Nv<3(TBn3zeGy*^YGgJmB"
     "1{4KI3?u`90RjUw2RIB11O-S86a!!Z0s}+^NE{0U1xO4O15g801qVnR3ls%N3={)E0W<{$XdDY91xO4O13&>JcpMls1xO4O15g7L23RZx2R29?6a!!+2PiBH1q20%925g!"
     "0u%-aJPI_33=0$ja3m}WR0l{r1r!2s0u&nsGy@b0YzqY>fB|F!5EKO}B}4*{L<0dJ1GE940u%!QKml|E0s(L"),
    ("カ", 35, 10, 27,
     "paOFO@Nfc@1Mna*1Eg_)17rnA3<b0SKml|GSOv5LKmim5R#*py3KRoC0Tc)LSPTUO13&>32l!YF1q1^?0Tc)LSPTUO13&>33p{8%Xbc4e13&>33Off#96JX{3<U%OKml|H"
     "I1CF!NDKu815k7ZI1CF!NDKu817IQpBuESjL`Vz;1Os3J0s|xlI2;8O0~AOM1q1^y0RvP8NDK=^1vnf91Op%eR0RfD3<g97I2;rMAOR#62UrXk1~msr3=0$jFeC?PET|j`"
     "6ap{;6b4u<1q26pEF=LyBseS!1te%J1r!5N0u%>43k5_4C_D=VBmqzX6a^d$1vCRB3p@)2Gy!k}6a`cQ00I;R3KdiVfC5wl0x$!F0-ymT0|Eh10Yn1=0pJ0kA<z"),
    ("キ", 35, 10, 27,
     "kOG4N@L&R@0q_7p10+Qx0%3rJ21pE)17HG#23Q4@0Z;-I24`4z3KRlR0Tc%KNDLGMU=#)TNDKuOU;_jN_(%)|6kr1sY*>s66ahd10~B=!NDOrp0zk9|NDPz$Faop&SOtUw"
     "FaZ<=hj>>D1r$IO1^8$T1r$I76!>Ti3KRh_0~82+cx($40x$v;oLGDd6ap{;#0N+Vgaa@E#0E$VgaSYTk`x6<3<VSeLht|s6i5sT6any10u&2O3lswIPyrMLS`-8DV59@^"
     "U;>l@@Nj{U"),
    ("ク", 36, 10, 27,
     "Z~}w_@PMQOk-z~I1x5wL0<ZxT21o|f0iXgD2S^8|1r!6IB={H%BmsZ{6b1Mw3lsx@0~81NC=3M@0$>6Z1vrd&3nWkiBnK!gduR*=6ap{;BnCJf1%yZ(1rz}w10)7G91Da7"
     "NDK=kAOa)?NE`(e5(6X!NE`(e0w4k;2RIxG6axVRGzT~w3nV}TBnB893v>lo93%ly10)6r90gPb23Q;g6a!!bGzSO;GzA6+XdDV80bm0p1_uZ?h%5>u0dN5%2iPnMBm$5E"
     "B)BXK1tbEn0~7{$JPQgm0>A+zC~OM_Gy?(P0u%~78wv$f0`L$d3KfI`@Gt|E0|Ei?Pys{(5&`hA5%7Q"),
    ("ケ", 35, 10, 27,
     "a07$`@L&R@0`O1+6jlW!vjTt=1xO4A^aF4d1y}~v6a!!a6bASx925g!0~81NC>#_5PyrML_&5v;6aqj2BnS973=0$jFaab5IE+{<3lsq$0we`U9CZgc92FD+5CS9xNE`}u"
     "2RIB1GyxDK1xOqVbOksZ3KRnZAOj=^C@cjO0s#Xg2RIxgKmjBLC>#YO12hLX910WyPyr+b2pkG@2S^+w0Z;=p1`Gyd23Q;l6a!#H1qcNMB?bp*91A1?U;`8e_#6u)0&oE&"
     "2goc7Bm<BF6b7g~3M2!tBxqa;Gy}i_6b5_?3I#+0&;b+$D;gDK0|D>@)B*wU5CMb(5&`f~0U{yrPy"),
    ("コ", 35, 11, 25,
     "Faq;~0$>63qykU^6!m2k15g4K_*e`D1Ore46!=&S1q1_70u=aI3<U%OPy!VASPTUO15g4K>}U)H1Ore4B;^N43<U%OPyzH52S^MB1Os3K;}i!-3<U%O@K6C12S^MB1OxC;"
     "0u%>G3<U%OPyzH52S^MB1Ore5^b`k33<U%OPy-b92S^MB1Ore51O@n53<U%OPy+-7_*e`D1Ore51O@n53<U%OPy+-7_*e`D1Ore51O@zT1q1_70~GaZ6a!EL^rQn|^P~ar"
     "U;%;wFa"),
    ("サ", 35, 10, 27,
     "KmmgS5CVe%paYZw0i=KtBvlj>6jdYw5kLYo1xO531~?1~L;)}ZGzC~x21o})126*w1t(Z%SQiTg1OqSw1O@nb3<U%OFarby_;?Hj1OqSw1O@nb3<U%OFarby3}|dvJOu;;"
     "Fas0{7Dx<A7Dx;W8WaOC12hFl3}gp53<@*@FaZN31xO5JNDK-j0|8(Z1vnfO6BGtG90e4R6a`#VNE{RckR(+!1qV1B3KRl>0i*>6SR5n)fCE$&76)h?3KRp70wf2>910`>"
     "paUcam@En;0>A?l1$ZnA1tbFCBnBu<3koy>@Bt)D3kn590q_t56bcIp1!My7FaeYU0`Oo0L<17=pb`=AKm"),
    ("シ", 35, 9, 28,
     "U=i@}L<155@PGo80|77s6axYQumTho1#|)sR09$La03)L2L=U10|Ar+U=#&-2L&Vo6c+{sL;^qo6a@@u925fr6bCp93KRk`0s|BZ3rrXc3lsta6i5sU6apXubOjm<910Wy"
     "6a`2O3KRh#0>l**0u%-~90e3G0u%=*7X}4X10)AH925gE0u%>$3<XpLNDK-T0x$v;2WT7x6ayp&I2;8O0Wbm-3tR{sR0cR43lsxD0u)LcEJOxK90e2sKmw!%GzLf<3KRoS"
     "0@Mar91A1?P^1M02WT7%Bmz(YBn37Xh%5^v18@Tr2G}eLBm<BnxGW0=Bm<xV6b5)a3koy>z!U{ITnhz60nh^!Tnh>XR08k<6e<OD0|M|60i**00q{TrL=yr5@Q@+!kN"),
    ("ス", 35, 11, 26,
     "Fah!+BLV?{0rZ3ca02v%18@Qq2lyxqBya*02lzM&6aruZ6bJY?3?yIz6bJZ73KRlR0u&3(XbcM^Py!U?21pzvPyzG=1~?oF6a!!alSBqM910`>@Bsrf1~?oGBm&?812hE("
     "I2;Qk0<ZxB15^e`91A1^fC3YA28cux0zd<F1_!7HWCI`pGzA71_y-0BG%zFum@If43KRn{0VD=!JQ@sG93%li0VD@FJPI@l3@9856aruZBnV6jbP5az93+4P6a^d$1w;Y^"
     "L<$TF6atVW1yln85CH>p0gwV@0$>3HL<6t`Bm)7U0Rtofz!C5P0s&9"),
    ("セ", 35, 10, 27,
     "U=mXT0q}4FlmTEN5&@6{lmikYbOC?^1O+$@3-kg&0z?H!2V^A{2MZ)H0#pT97AJTN1rz}w0~7@&2lzM(6apXv6!?e?Bp?D5_=pSz6af$d6sUYy3<?wi5CRkjcsv^#1q1~+"
     "90e2s5CRknEJz#$WCkc43nU-{6e<-s3=32R2RIxB6apXtR0TK;3p54?NE`|j13**-I1CFk2S^+WBmqDH5&;7Q1vm@~GzBOu3M2!N0|W&~3q%GO90f!IfCB^tSX2iX1ylln"
     "0~A;XMF$us3=0$jfCCix7z_#&0e}J&2KWdJ3KRi=0VE6f3<?yW10)Ol3KXydGzAKaIt3KK1N21D0R!|D0q_tJQbBM"),
    ("ソ", 35, 11, 26,
     "Z~+4Z1E3+`0s}MyfCE$$0s%k)19Ssm0i*#S14IQEBm+<a6eblk0uTZ;1_vkyBm+PL6i5sU6ao+eBnMarBm*!M1xO4E6agRuBnMarBm)ou6b3jP1r$I7BnMarBm)2g6bCpQ"
     "6a!ELBnMavBm)!$NDK=U0$>9q2RIxGL<cw=1rz~r10)9sEDJ;hNDK=U1CRqG3mgShNE`|j0-ysV3S<XJ3=1T1L4*YdNE`(e0$>BQ1qN6g3M60wlm!L{XdDY90bl_nCKsq2"
     "3nT)70~7_wEDIz9kO3qIm^=z31F!-V1!znPGy~8B6b2Yv3kpO6-~l8&3kn5P0|D>=0~9560s-(K0h9v)@L&Tp0}=u7pb_wZ"),
    ("タ", 36, 10, 27,
     "fC6&@@PGl7qXEDIBt_J~0~A=LBm$rT6b1MQ3?!ff6bASh3KRl>0VMb+3nXv>BnJ2>3<VScPyr+bIGkt;6azp4Bn3De3WWwZ93&tCGzB;u3zP;Z919c!AOa)?NE`(e2L=T+"
     "1vnf96agRt6a`2e3KRz@2L%*3910WzKqLhy919c&$P6R{KmjBN2pkI(1q{dwGy*UI0~7@u3q%IE3=1RyFatCP24n`990e2uKqM6h1{Ee3m>dfvPy!SM=xihbU;`8fxI7gK"
     "3knniZ~+trh&&4lbOC?^6bC453I&7$kOCA6OdARXR00740|W!G6a^X;bOQqLAOoZW0s-(q0YnoL0q~#^@Sp"),
    ("チ", 35, 10, 27,
     "Q1KCBZ~^p`0$>C5lmlP`6xLS@3={)k0u=Z-925dz0u=Z-3=0$jU;-5QI1CFE0#E@06r5O03lsuC19W9b3<_idAOZAP1#}<*6a~gu2Q~@?6af$c6bATs3<?wh5CIeh_;?Ho"
     "6af$c6b77lYzh<s5CIeltXO;s6af$c<Oetm3xok6)CD*k3WP8L1B3+z2S^+R6azv5KmjB-h#U$O1Hb|l2B;hhBmvMQh%5^v1K<M`2RKX%1tbIT0Tc#Y3kn4^1Mm<O1se(#"
     "WCHLY1Ed22@IV1%0|Ei?fB_N_@L&"),
    ("ツ", 35, 10, 27,
     ";6d;p5kdoW0}wHg0rV6C15^_N0WbrUMhX-IqyZoU6gL|b2Pg~+L?#t90w4ku2Pg~+6bC2_3q(i^3lst%0u%=*3=0$nC=3fU1xO4E6agRs6b2{^3ls)83^WEf90e3G0Tc!}"
     "3={=83^WHg925gU6a_d8Bq$st1xO4F6aqj46gUhd3p@oB1~?oA6ahd26bA?_1r!Pk3I#Ms3=0$kPy!SREDHsM2RIxG6arur1qubE21pDGBya=N21pzQ6asJqv;_x9910|G"
     "1C#{@2Ur{nBmr<VB^C#W91A1@fC3~3xGW1K1E2#G1(-YvBm=-C253AAGy~89BnKEw3kpO6@B$PCJPQg1L<0fv5F`o(bOQnKFam@F0`PDHBohJw@URi^Z~"),
    ("テ", 35, 10, 27,
     "Q1M}q0`!CeaP*{L0Tc!HHVOq4U;z{c_&5v-6kq`q2KYD(3KU=g6bk%I3KUQQ0~7`NN(B@H0Wbsf!~-w`6!vxs6az2=1O@nb3={(}0|W*5cnlN+Farbyyl7k$126*=y9Y=t"
     "I}`&j1LOxd9ApD90@MXK913IsKmw!%2RIxHBr*X|15_0T2Usix6at_E6a}~}1r!6o0~7{`EDJONzyTy^JPI@c-~$u}7)%QaGy?(f0Tcy13kn590`MRM6bcn&0s-(a0)zts"
     "@Nfe(0|Ei?umSLp"),
    ("ト", 35, 10, 27,
     "KmmdQ@NlF7@K6Dy0`O1)6bDEQ6a(;30Tc&F3={+KPyrMNNDLGM@K6C12S^MQ0|D?r0u%>G3{(RG5#Rz82Uw&70s)``6bEP*1{H(@0s&wG6bHx$76oJiPy!SO_!tKU1vF3s"
     "6bJY?3=1Ss0u%>GET|j>6ar8J6bDEQ3L7kF925g!0u%>G3^WA_3oIxM3KRlh0u%>G40Htw3oHc`0bl|Y2S^O01qurk18@Qq2S^MQ0}ufMgaU8^6bDEQ6azp30s}+=Z~_!q"
     "3={)^0uus&0u)#b6a(;30u*c%1MpA-6lxR$@K6Gz0`O1)qyg}7f$%T"),
    ("ナ", 35, 10, 27,
     "-~y8Yz<~m!12JF&#ARdy0Wbm72UrGV0x$v;wg*@THVPC2Fai_@_-G6i126&<2l!|V6az2<6bJZd3={(}0u%@MSR51sFai_{oM>zm126$3r3Oe03PltHFagvCI2;9J0zd(i"
     "BnLPgBr^iw0Rt2TNDK=U1Mm?712hLX910WxkOCug1qVnRB#;4=1qWCh3KRm60wg6C2Y4I`B%lE#2B<6xBm%GjB$zA;Bm&R_6a{E33k4(t@FWK)JPQgm0`LF=6a`EQ1w;Yx"
     "AS4<EWCHL&0)zts@NiTE0s-)#0uk_l"),
    ("ニ", 35, 11, 24,
     "K=FZq1N4LgU;*@`0Z;-I2KP4$3KRiQ0u%@MI1CFE0Z;-I2lzM)3lsrR0u%@MI1CFE0Z;-I2lzM)3lsrR0u&4UObZkNPy!_NMI-@G0raE+U;*=k0bm02qXIwz^uz)%0~Gaz"
     "6az2=1O@nb3={(}0|W*5cnlN+Farby_;?Hy126*w1^9Rj6az2=1O@zz6az2=6#I)5126;h!~-w^^uz%`5%Pi&AO"),
    ("ヌ", 35, 11, 26,
     "Fah&(0dN8IgadE_#FZogU;-5QND34JU;-5QNDL%k0u=a23<?wiPy!U}XbThrPy!U|2S^+R6ahd2gavd+90e2sKmlY02M7gJ1~?oABya;X1~>&Y1~?oFBmr<F1!x8o1~?oF"
     "Bm#f~BnQYG3M2xc10)8h910`?Z~`Ml1*iv90|Egc0)z&r2L*H>0wfg{2lxjD6(j)=0VD^Q4451WBrpOL1$ZnA40sF+BmqDJ6b3jv3k4Jk3k*0M1r!2M0VD`a3k6gK3p@)H"
     "18@Tr3LFaxL<2+x3JVMc6ajDnBn4Ch0T2RI1r!6217rdLPyqu}0+0bT0|BrC0~7<m5%3TJU;"),
    ("ネ", 35, 10, 27,
     "zyovw@Nfc@@BjjYHVOq)0-yqvNCspAkOCBSNC!nEkOLI>7z_mz0e}M(_$Uh$1Aqe*_$Uko6ajDp6r6Y*3KRlx0~DGD2S^+XBmr;&#0NMW3nT)70i*>7I2;Qk1Aq|%17rmT"
     "I4lY@0s&wHgarpkECqA}0w4lZ1qKIr3=1R&2nJLF5CS9@xC{#f1xN-3Bmy8L2FMHx1q(<V1rz}w0VFs)NDK=U3JfR=3lsxD0~7`bJPQ>#3=1R$3oHs00YCv11sn?s1td5O"
     "3q%DA3?yI!6ctoB3=5P4U;&gk3=0$y14IIF10(|i00R^_3=0$i5CH=e1CS9g0~AaP6ahd1@Bjl8MI-_6U;>ozfC6&?um"),
    ("ノ", 35, 10, 26,
     "@Gt?A@L&O?1MpA+v;puy0u%>G3<?wh@IV3-SPTjj0q{Tr6j%%e6!1_K1xOqP6!1U+6a`2e6a(-;0~7~H3=0$j@Gt@-NE`(e0q`IKBnC(vB=8Uc10)7W910Wy@B#xg21pzW"
     "B)|az15^iC90e2tU;z>XbOi=z910|00)zzy2Y4I`BmrOpG!+I1m@En;0&oH(*enVp0+0g~1*j|w1tbEnBnD_a3k5U+zyTykJPQRh0|DRz6b4KS3RD8{5F{K63S<KCFaneV"
     "0q{@(WCH^5kOC9~0s-(~"),
    ("ハ", 36, 11, 25,
     "fI(7Y0q_I#B;W$%6(j=C0u&Y}3knnlNDCAL&;k@l3<?wlNDKuO0l)(kNDK-j2S^JP1Hc0mNDK-j1xO4ez!U{I90fF33KRmM0Tc!}97G043?!fe6b3j93lsws1xO496akO}"
     "6bCpA3KRkZ6j%!s1AqY(1vnf96afMh21pDA6o3O11~?of009&QSPB#ZU;!jZ3=0$k5Carg3={)k0~7{090e2s5CRkiNDKuO0YC#31xOquAOREwSPK*aFasn9I2;NT0x$y<"
     "SPUc}0wf1W93(&j6bDEQ1rz}gBn1pO910WyKmim5I2;QU0uTc<3K$#<Bw!>MJPITb0RuDz3mgR$0$>9a3mgjyGy^aJ12h^WZ~+tw3k5_20Z;)0Q~`i=0s)W$Gy;$VGy?+A"
     "0TctE0RsdB0dN"),
    ("ヒ", 35, 11, 25,
     "Fam=C@L&R@@L&QIRV1JR5`Y2}NDK-TKoJ5HGy`w~6i5sT6cQ7pZ~_!a3<|Ub1_~4bU;-3a21FGW2RI8917HFaSU0E)Bwzv*_(%*26ar8J6!<tC3lsxT0u-3M3k4JbKmrs<"
     "d@C9iQ~^K&6i5sUCFBE80u)FL3iK2M0YCy2NDK<}Bm+PK6j%oIG(Z9rXa;pACkzV|13&^42lz+~3KRiA0Tc%KNDK-T0YCv11^7q|1r%Td6b20VJQM?90VD+r{0tiu18@RF"
     "B}zqP0)PSZbg%&e1GF;|0YC"),
    ("フ", 35, 11, 26,
     "F!F+c1N4LgaP*`BU=#-UNDCALU=#-UNDKuO0Z<eM_*e@R15gwO_*e`D6ahdK2K;CX6azpM3M|V9NE{?U^fX8e3nV}T^b`g-90e2tP_hFw1~?oGB=7+OL<dM51r!315fTGb"
     "1y~#k6a!!a1EdBASR4u@0Z;*i1qKIr91A1@U;!ir78jT-3nT-8BnHSV3M2!N0VD^QEDHrB1F!-V1!z1A1vCQC0~7`rTnYs=0|DRxBs>cW1ylm?5CRkh3I${X0`NeD0|Ei?"
     "U;;D)0s-)_0RjQ=Z~"),
    ("ヘ", 36, 12, 23,
     "umK_g@X!N90|D@m0fYkZZ~-(12L?0)0q{TpBn3zYGy?D-0we`!2L&Vp@BjiN1(*di0nh^^2Dk?_1E2u|BnIdOGy!k{GzUmLcm^~B0Z;=J1qVnR3k3uPhy^qPKm!y9NE{19"
     "2Y3fW0w4ku1~?oFWCn-^Gy@<c7%U1T0|5gh1&9m<Bp?D52P_370w4k;1qWCh3KRn%0Tcxs1tbDM0W=0k3=1RyFas0}1tbDs0RtokC>#Y80zd*31tbBG10)3)3=1Ss0Ym|?"
     "0yGN@1r!2cGy%{7Gzt_0Z~+qm@Bjlu0`SlRH1O~N69GT"),
    ("ホ", 36, 10, 27,
     "zyShN0s-(4VFHu_QGfyTqyu2ISfm0_6a|J@b_x^%P!tCESR51rP!tCESR51rP!tCESR51rP!tAySez6BP!t7w2RIyi3KRlRv^X530#E`p1r`+)I2;re76l{&Z~+4p1}F>*"
     "1UMW72RI581CS&r90de890Ue93?zU96b2|96gV6dND34KU;!jJ3=0%E925sQ3?u<S0VD<}90e3O925me1|$J60~7@~93(g#BnL<Z6aydv6a_dO3IqlRI2<GfI2;8O0uTcf"
     "1q&z)3ls-P95e?AEDHq`0}uf;1_&Gl6b48P3p52R3N!&A0Rtoj8zcrOEDA&$1tbFjPy%!XOba9eWCDNzbSecj0ssR<0k8uk1B3$*0VD(95)otr0Wbj)@IW!}AO"),
    ("マ", 35, 11, 26,
     "AQAF%0bm03qyta`^t1s$6b1KZ3KRlB6b1Nb3?x7l1^8$T3KRh_6b1Nr3lsw|6b1Zv3?wil8s!H_910WyAOmCt29!t~3nT&{0aOMU2L)sYI2;Qk13&{L1qVn4GzCZ;3nT+j"
     "Bn5Z|6a`2e3nT+z10)7`2L?zS3nT-810)3pxEu>41E2yl2bdfSBm=+!GzN$a3nT;Z10)5A1tbCR00JZhcn35A@Bjfc2S_XhBmwXM0W=2~JPQRR0`MRMBnK=C1w`;b10)Ly"
     "R009;Py=KG0q~FmGy?(fzycEi&;"),
    ("ミ", 35, 11, 25,
     "KmwC8A@Bk8G!qg5fC3a%^b`SL0u-nxCKW^iU;-5QNDCAKU;-5QI2;rLU;-4Jm>d)WU;-42%oGA(0`w&s8w?ZzU;-3%^a5Z46u2iQ6*K~10u=Z-925dz0u-E>925dj0VI3e"
     "6arB61SKj9925gk6a^M_^aDT?2FNEC6=VT06bATM2MYxh0WcH>_*fhyKokay$Q%>{KokXg%m@q%6aql>B`O;n3KRiA0`#<C0irXs@Q@J_69fYRAO"),
    ("ム", 35, 10, 27,
     "fC3{D5%7=!gaZQbU;?B9@K6I37#9W#1r!7DP!t773<?wiFahuZ6b3jP1r!hg10(^^0u%>03=1R!R0Gfh6i5sTqyfMb1vnf9GzA6+2nrMfumThYI1CFU1qV0`BmtlU6bC3A"
     "3N!~u3KRpN6a_dO1vCXn3?u=70Tc!}3=0$kBnL<e6a#<*6bC3A3KRhX6a`2OB!DD193&DX2S^GO0zd;a1~?20bOuNa6az2<L<dL)WCaFD3<VScAOaK>23Q9cCzuNq0w4ht"
     "2KaakBrp^O_;?Hj6agR<1^5UII4lbk0w4nvh@1#K3k4JdAOjS<8yW>93=0KB10VtvS|#)p126*glmY=@lp_)mAOjQw0iZ$P0gw"),
    ("メ", 35, 10, 26,
     "@Gz3_a08SA@L;3^&;b(xKokW?3<U%OzyUM^0U!ee1xO496tDqg0|5X76i5sO6rcel1qTH*0s{mENDKuOpaT>IC<asoI2;8OkOLG2SOzo(I2;rMfC3~3cm)&(I1CFE0)Qk1"
     "42TB?I2;8O0e}NE1q;X=B%lLC3aA_f6augT14IUh3=1T10TL5r1(*gT0Z;;z1qQeUBmqDJG!+IH_yr^ZFajjV9C!sJ0Wbp;1(-YsSR4fu13)AOXgmrO1~?oG1tdTLBsfe8"
     "L<R^f3N!*x0~7{K3k7rw90fE2U;!i?3k6gI0Rkio1tbEH1C#<V15^Q^0b~LJU^D{(zycHl0s)W#6a#<"),
    ("モ", 35, 11, 25,
     "Faq?10|8J0^rQn&0u=RSBv1kr2lz+~1r$&M6bJZ73<VTW0u%@MNDKuOPy!SS3|Q<16hHwaB?mYR3&kV>FauNvNC)%-Fas1eXvPW@126*=_;?Hj1OqSw6!>@y1q1^y0~Gjp"
     "3<U%OFas1USo{S9126*=H3v8h3)K_@FalHuNC)%-KqDjvSOtU?3I!AbZ~_zu_y`;Y6ajDn6bASR93+q=2lxyN6atU}BnvEvJPH&6paUcY3LBgo1r!0W19UZn&;bMV6aw%7"
     "0TPoE0Z;"),
    ("ヤ", 35, 9, 27,
     "uo3XE0TKfw1MqMG1B3!V5h5c3fMgXEBeVig0Rkij7Z?om1Oq?;L|6qh6($!L3<VScFatyfSO>@p6ap{<6bJZd3?wiD6!>@y3KRk$0u%?RTxbgv10Vtv2Z%fy3KmEl1rz}g"
     "0Tc@?SPTkO1vo4P6af$c6a^X;NDKu;1xOqP6ayduWCu753N!^s910`>FauNuNDCwdNE`|z0Z=g%21pDP3rHLbBm$rm1xO491PTib7#s^E0<Z%VNDK-j1qvJsBm=+#6bDEP"
     "R0<>m&;b+%NDPDn@Dv3|3<VSc10(|Q00R_A3<?wh009C4@DKwO2RIB16aw&20u&2e6a(;30TcyV6a(;Jqyz9^0+a#J"),
    ("ユ", 35, 12, 23,
     "Faq>+1Az3D0&o-s_BIL>18@`u_&5v{18@`u_&5v{18@`u_&5v{18@`uym$;018@`y%xDZ0190>OSPT>ca0BE8SPT>cfWj07SPT>cV6h+r1O-?O6axW30`vq0SPV1)F!U4!"
     "Xfy*b6a@$7Xa@@v127Z@_;?Hj1OqS>2Kaak1q1^y6bATs3<U%OFcb#(XdDFu127Z{{EP(z1281@g%krY1N6iKFah(k0w4"),
    ("ヨ", 35, 11, 25,
     "Faq;~0s&A1^t4d)!~sAQ1^8GD3KRiA6b1NL3<?whKokY|SPTjj0YDT5>}U)M6ahdK1^ZYG3KRiA^fX8e3KRiA1N0<F3<?whKmrs8_(%*26ahd26bJZ73<?whKmrs8_(%*2"
     "6ahd26btNF3<?whFajj?1xO4E6ag>;^fX8e3KRh_0~FUbNDK-T0Wbm-_-G6Y6ag>-6bJZN3<?whFai_@_*e`I6ag>-6bt-p3KRh_0u=gs1rz}=0rbQHKm+uo17Pu?Fa"),
    ("ラ", 35, 10, 27,
     "Kmzk)0)PVagaL2^6!kSE0&oKa1^6fo3lsuy0|W*5C=3e}0&oKa1^he<6aruYB=toU0$>C5lmcJ_1O@j;1{4Ee0|W*5SOpXVPy+-7_*e%d0YC!;1^8$RBtQcM1?*@XBmpo3"
     "6e`6BI2;QU13&}x1O+%OBmqDH^ae;A1r!5N0mKCcNGu8@U;|_o76)i73M2tw0wf2>JOv~IfCCf;s5}ca0+0bDh&&4gGy$*!6b3j<3kpO7&;cY|3kn590|D>@6bcIp1#|-e"
     "@DKr{0|M|+15^V70q~F_0q|e"),
    ("リ", 35, 11, 26,
     "Fav}GAOWNSU;?B95CfzGU;-2cMhX-I5Care3M60x6bDEQ6ax?f6bDEQ1r%Tc6bDEQ6ax?e6b48P3KRiQ0u%>G3={((6a`2O3lsuS0u%>G3={((0~A;b6ar8J6bDEQ6aydw"
     "6j%%t15g4K2S^MQ10Vtv2S^MQ15g4K2S^MQ10Vtv2S^MQ15g4K2S^MQ10Vtv2RIxQ15g4K2S^MQ10Vtv2RIxQ15g4K2RIxQ0}ufuNDK=U0#E`J3tSWf0RtokI2;NT0Z;-I"
     "Wn=|N90e3$0n`NsNE{0k18@U$6&43rEF=MN0u%-4ECmz;kR%7VJOv~HkOCA2m^=$K0k9-kTnYs=0l)$j25buo1w;ej0Tcxc8yW><0|D>=1H=LW@E`$n0}=u7U;+ao5%4e"),
    ("ル", 36, 10, 27,
     "@BjgF0q_73QUjFm0`w#S;G_i?7z_#&0pKJ@3k3uPI1CFE0pJ4^NDKu81vm@}6anA@6bCpA1q1~+3<?wh-~to}I1CB|1vm@}6anA@6bCpA3Iqi>3<?wh-~ki|I1CB|1vm@}"
     "6afGM0s)`_6bCpA3Iqi>3<?wxBm$5D6bCpA3Iqi>3<?wiGy{+U6bCpA3Iqi>3<`9R0u%>03<?AVI1CCj1_~4bfCCf<C>#X@1xN-I1qTcY6aqjI0s|BUI2;rONCyQ5C<_z="
     "AOU0tI1CFE1*i-pAOl1N2RIxG6a}aZ1rz}g10)A%93%yZED96?5CJ3xSR4f;1!z19Bmy7-BnLPg3N!^sJPR}fKmrs67%U1@1sFUF1vCO+0~8A^1tbFkGz%OG1vCQzZ~+tr"
     "3k5U+5CJp=L<0e!17rd~15^V6zyU-8Z~`O)0q_C?0s*iAzy"),
    ("レ", 35, 11, 26,
     "AOVB}0q|g?1MpxJ1x5-K1AqY%pcDp33<U%OfFuKu6b48P1q1_d12hAG6b48P1q1_N0aOEU6b48P1q1_NBnAg00|8JJ21pDA1Ore56a^RuGy*^r21pDA1Oq?=Bsd2JBmyuL"
     "21pDA1OqSwBnLPg1r!4?6b48P1q1^S0RtolI4mRrFcbzz3<U%O00J}zNE`(e13(l8NDKvJ2S^+WBmqDa21pDAL<U$K3M2tg6b48P1tbLrNGu8@0$>ydSOx_K2Usi$Bm!_0"
     "2IwpWBm#gG2FNT61tbEH6b7g~3N!(rBno&u3N!-&umdCoI7|ve0^kEQ3p@%1L<0fv00A@_1yln8@IV7}0|M}X0yF~x0r0>P@L&"),
    ("ロ", 35, 11, 25,
     "Faq;~0$>C5qytd&#84Cl_*e`I6i^ff_*e`I6i^ff_*e`I6i^ffNUT^43KUQj21pE>2S^MG6i^ffNDQP%3<?xb6b48Pq(}@36i^ffNDLGMLIV^?3<?xb6b48P6azp46i5sT"
     "6i^ffNDLGMKmrs<3<?xb6b48P6azv76i5sT6i^ffNDQP%3<?xb6b4wNNDK-TP!tCESPTjjP!tCESPTjjP!tCESPTjjP!tA8oM;RR6i^ffI4p|?NDK-TP!tMWq+ALVP$X5P"
     "RU}XYlmkKolmk!!g92azg8?7"),
    ("ワ", 35, 11, 26,
     "F!FK%fCKb|0bl|2lmlP^6bAT61r!2M0Tc%KNDCwZKmim6_*e!M13&>32KZPE1r!1>0Tc!}tY{1i6az2;6b3j93zY^)3=0$kFaZ<>I1CGv1vnfE6ag>+6b3j93nVin1~?of"
     "Kmim6I1CFE0w4n<I2;NT0zd&21~?206aoMOGzT~wBmqDH6beiW6az#DI2;NT15g3v1qV1B3nT$x#0CdQECmz-Z~}A%1_x*?1r!5-0we|(s2mFgBmsZ{Bn7A}3N!(r0VD-z"
     "JPQRR0|CGRBnB8<3I#L+@Bt(XEDH(+L<0fv5CS9>WCH>4Km&9G0s-)F10(|i0r0>9@Nf"),
    ("ヲ", 35, 11, 26,
     "Faq;)0dNEKlmTG$qyu0S1^7q|Bmqzq1^8GC6a!Ec1^8GD1r!266b1Zf3nV}k1^NaDNDKuO0WkD51~?oA6fgnwGzT~g3lsw|0Tc)LNE`(e0Wbj+2lz+~3nV}R6bJY?90e2t"
     "KmimBtauy?Bv1k521qO<0${`i21qOg6a#PrbOja%SS$r3fCD537nm#y1tbB00VD>PJPI@cpaLWZXgmuABm)7!0u%)(ObZGHGz0Jh6bd{G3I#+10q_6;BpL-|0|D?b0)zts"
     "@Nfe(0|Ei?umTbAU;"),
    ("ン", 35, 11, 26,
     "U;+aI0iXgD0|EiS14IJ>aAX4l0dN6?0|77rlmk!!BnAfsWC8&I0Tc%a1_eX{Km!y7I0pt)6BGwH3knnhFas0?cn1b#NDK=U0w4n<2Z$UCGzCZu3KRhl0wfC@Xe<ge1~?oA"
     "6d(dL1qursC@cj;2RIxQ10Vr(1qwU`L<L9;3KRlB5(8uf3I$XLI2;8O0e}Gl1EdBx919c!zySgSWClna1r!00Arb>r21pzV6a!EK)CO1_3nT$hqy+{CXdDY90#E@Y1vVFm"
     "EDIz9a03(u*enVp1CS)REDHrB1E2yF26#LR1vCP{6a^@33I#*~&;t})3kn5P0`LM98WnT{0`L$4qyqv0@IV7Z69NJ7kRkAp"),
    ("ァ", 35, 15, 22,
     "Kmzka0-yo(WCD-^6!j$}kOCC=C<PP)fC3cwC=4V4Z~_$ESPCR?0u&0%7bqMB6aioY^aKSc93+4Pghmtx7#s=|1CUW9NCgHc93%nY0u%*^910WzkTL@_2N*0U91A1?fCF>}"
     "C>#U@2pkI}0)PQz1qUb`3M3mO1E3@aXdDZ41F!-V23Q;mbOX>NC_D=!0|5gR1K<J_3p@)2Bm*E4@BtJG3kn591Mpyk0|D@G15^S5@Sp+%0uk_F"),
    ("ィ", 35, 13, 24,
     "@IV0*0`TBO0`RZ{WCH>4U;zUp2L(g}0q`IJ12hLH1~db3VG;vG1qV1B3KRoS0Rz+qNE{0!0#E{^6$e-x3nT+z0u%){Cx{#iBm-~(6b0BU3nT-O0~FW{3k4(tpaK*J$P5J}"
     "1F!)U1_)eO3<VSc&=dtM8wwUk3<U%O;3Nf91xO491Owm$gat?p1q1`|Ga?iPNDKu81Mpx21O-S81q1`|U;_jNNDKu81Mpx21O;3L1OxD30|W(I6a(;J1C#^sU;&f?@Nki!"),
    ("ゥ", 35, 14, 23,
     "umJ;P0|D?5QIrEQzyowuWCNfAga$|jWCD-^6b5HVM+PJTfC3Z;_!tHxfC3Z;_$UPw18@Qq2Pm9K3=1T10u%=*3<`w@C>#_6Z~_zuC=3OJ1}F>*6asJp6bC2_1r#GRC>#Y8"
     "0dN8o3p@oB009Fe1}F>*B!B|s1}Gc_6as(&)CMRV3nZWdgarl%I4mRrpaLW(h%5yZ1Hc0m28b*R1tib`Bv?!eGy&iP6b5Vy1vCQz@BtJB3>z8+R08lI1GED0Kml|E0s-)F"
     "0WuNrAO"),
    ("ェ", 35, 15, 21,
     "Py+Kq0-yr)WCD-^6!jG(0+0g~_y`;n0+0g~_y`;n0+0g~_y`;n0+0g~OlWKr0+0g~Ojv9S6atU}bO$&L3UmUH0dxmA3<`7skOFiEI1CDO0)PU92S^5l0&oHpWd}$HWfTH%"
     "0u=Zt925d@0u=Zt925d@0u=Zt925d@0u=mA6asJp6#PsS0&oKKgaU8@^n?L`0rFx2Km"),
    ("ォ", 35, 14, 23,
     "@E`$V0nniWgaV)g^kf5o0rW^T0dN5n1;$7Q3KRlx0Tc)L7z_&(0&oEo2lyBa3lsuy0Tc^d2s~IE3lsuy0Tc>*3@ZmX3=0Yr0&oGO2Q)YgGy#AEga-%)BsdH-paKI#1qT=m"
     "3k3u?3={*90RvP9C@cj8I1Cg6kW>Z-C>#p~6gUhN1AqY}1_wAC2nRGc3={*90~7{0EEgpPC>#_6kO3qZEDHq$1!x=;1E2#G1}q9RSR4x!0-ymD1q=%XL<?LC1r!0W0~7@`"
     "0~7@-8U-W+zyd@A0RXfC&?Ex^AOds)0`LF=0Z?JE"),
    ("ッ", 35, 14, 23,
     "pb;Vy6aoMe0pI}=1GED~0|Ehn1H=Wi0#E@&B@_oJ3^WA>1ylh*0VFsK6b3j7BnBu43k4JbPy-YPC=3Mz1vm^O2Phl`6kq`q1vm>72Pg~$1O+%86a#Q12Pg~_1sDtn2LuK<"
     "3=0$jZ~_ztC=3b|EC?4k90e2sfFwK%6crQ&I2;QU1CRm~3JV$qR0lX51r!310i*>7I2;NT1CRlf1qVnR3nT%M15^bD2WT7%Bm$rVBnOx*3nT-u0VD=^JPITO&;cX|NIVNP"
     "1MmVA1sF^U1vCQi5CaqnEDHrh0|D?L0VE0qR09F<Py=)V0q}4EGy?(w@UQ^_0q{@"),
    ("ャ", 35, 13, 24,
     "z!C7U0Rj^w0`PzWgdq|mGy$+w71RTe0yGCG2ZSXgfB{5E6&5E*3KRlx0TcxW2lxmK6a#Pp6bASx3<VScU;z{cXlzIf3lsxz6b2kf3>z911UMWda1;d_1_vk%3Pc4c910|G"
     "R0b#v3p52N910`>a05gII1D5PC>#qU0+0d&0s|B{3<U%W3>X{>Bm&R^6bC2_3KR+p91A1^-~ki{C=3fU1qvhs@BkDAI1F?H@DKwOI1B|810)0RAOjQ!C=3M@0RjU8@Gt@t"
     "3p@%G0`On~6a_m96aw&YlmqZ^0)zqZfPvr"),
    ("ュ", 35, 15, 21,
     "U;^|M0|CGR^fUv&0Tcz+3KRpt0Tc(w925h<0Tc(w925h<0Tc(w925e;0Tc^-NDK=U0>A+zg*Xfg6avt+I1CFE0?+|-BsdHU6alaSk`x6v3<?wj5|G3NI1C0v0&oGu1xN-&"
     "18@Np2lyxq1q1_d0Tc)LC=3Mz18@Np2lyxq1q1_d0Tc`TJOu;;Z~+tr`Z^Q?Z~^p$1AqhcbOE68QBV"),
    ("ョ", 35, 15, 21,
     "Kmh~vL<0ek1N3x|B=t2EkQ4>@7z_#&0e}<*_!tZd6ajz~1<Xhc3KRi=6a~u%I1CCD0f6)bI1CCD0e}J&1;#iG3KRi=0u=Zd3<?whfC3b}SPTjj0e}M(3%p1S3KRiw0`vqp"
     "3<?whZ~_!XlsF6u6ajDo6bJYi3<?whZ~_zu_!tZd6ajDn6bJYi3<?whZ~+tx{45F-0dN8Ign$9`gpdLAV*x+"),
    ("ー", 35, 18, 11,
     "Faz|20|8J2^t4a|1P1qK3lvZT1PAz7925aS0|W>7SR51qKm!B^_*fhi0YC!;2l!YV6ahd31PA<l6ahd31Pc3m6ahd3^t4a`1N4*uAO"),
    ("・", 16, 18, 13,
     "P%@ALR03cF6a^Lq6aqj36b3j36ag>;1O`|N1Op%e6le?-0T2NM1y~#f1OX5M6j&S-0U#6yI2;QUFaiVxToeL8Bnle}Bv1hZR09EU0s|BS0zd"),
    ("、", 18, 24, 14,
     "Kmij0zyUM^umc1I1|$K10~8ns1r!5d0u%>01{4DUKokd92P6S76a{Du1r#s>6a@!3919cyFaab67%T+@17HIb1_&Gl6o3L01q=!l0gwR{1r!0W0VD#@0RjO~"),
    ("。", 16, 25, 12,
     "KmjuWfCE$mU;`8e7X}mqKmrsC92g4}0x$yv1`G=o2Mh`X127Z^3<VSg3=0%66bA@23=0%60|W;M2NVko3Iqc%0u)>n0zec63mgjt6i@+l0dN8|0zd"),
    ("「", 20, 7, 20,
     "FtJbp)B!L96qOVMFarb!hztt^126*w2Z#&{1OqSw1P6!=3j_l&0|W<%3=0GUFarb!NK6X^126*w2RIx%3Iqc%0|W;+98?1^0|W;+97F>FFarb!I2;s!0|W;+929^91P3@A"
     "6o3N+2RIxQfCB^vI2;s!0|W<L6o3N+3tSX{1C)RPgaTj"),
    ("」", 20, 22, 20,
     "U;%Rikdy*&0Tf0W1OspZ6i5sT1OspZ6i5sT1OspZ6i5sT1OspZ6i5sT1OspZ6i5sT1OspZ6i5sT1Oq?<BNRvs3Iqc%0#ry03Iqc%6h=r43Iqc%6bFb53Iqc%6bFb53Iqc%"
     "6bFb53Iqc%6bFb53Iqc%6bqaR1OqS>ss#iCFap#9K++%"),
    ("が", 37, 5, 32,
     "@L&N0Bmx5z0|D@W0i*%&a03(t1|$Xr6a(;Z6a^Rx1O^BU3KRkGU=#%y3<L%k3lsui0fPZR0~8nx3I!Mp1r%TdlmRdT6b2Xz1P2%j6ai2qRTKdb0W<{|3<U-l3={((Aru8T"
     "3<?wy0aOPZ3Iqro1q1^C0aOJz3<h)-1O*%g1PUA!0{{b51xN;T2M7fO6(j{D0ssRP1~+IY1_cxb7zPzo0}uif2lxsE1vm@^Bm)8<0Tc%K3<U%@3<?whKmim6Xgo*^3Iqoz"
     "3=0$jP!tLrNE{mnI1CE}1~?2915gwt1UL)}BnBu93j_r?3={)UR5%O@BnBu93j_r?3<VTW0W<|D90eo>C=3e}I1CCDZ~+tsC>%5fC=3e}I1CCD0bm0Z2Pg~+GzKUP3ls+^"
     "3=0$iU?eyU3N!{N3=0$oC=3e}0#E`J21o@o2Pg~+6bA@A6ar8rI2;Ei2RIB16bmdH6azp56b3j93j}x!3KSJo126$3I2;882Ur{hlmRdU6a_2@925pPEDJ;v5&=*HGzAI^"
     "3<?wlTnZ!tzyY)y8U-{1@Bsn?^aAie0Rof*0s-)V0RRCK5%4e"),
    ("ぎ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@K6B)6b2X!1P2%k6awG^6Lc611qK)l6azp3as#9X7z+d#3<?whAOge{CL{$I3<U-l3lst%1GHEc1q25i"
     "3Izxp6ayd>1qb*D3j_)r1q2HW3lsw&6b1M!1q1~&1tb9=6a}nE919AB0w4nv1!_e|2ZRFxAOYkB2S_&v3<VTG0Tc!Y_&7WY6hHwK2JA>I8wC_V0Tc>cYZ?Yf3RFM=^dts2"
     "2Sfu<15^bTCl&=X2RH{L18@T*1}ID@2L=QNI1CFU0$>6Z1~?oV8!T8X1r!2c0~AOM1w;i33k*0M1tbAr6a`oXgarmD3M2t=6a{Dp26YA)3=1TH0~81NC=3e}1Aqb)1^6fo"
     "3lsv7Bn1l$_zVgZ0gwSS1q=KN6tDqQ1saPg1r*Q%^i=Qx0t55}0q`*4fB"),
    ("ぐ", 37, 4, 34,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Gt@s0u%-q3<L)l3lswI5CUWv3<U-l3={+K00VRf7z+d#3<?wh&;c|C2Nnec1sDtk1{ezz0>A<^2RIA`"
     "1P2@n1qd7z1F!=m1xOqV1PUAl1Pcrc6a$a}GzLg43KRu21tbB00yGCWEDHss0&oEXBn3z;3N#}E0V4u%0yG9VEDJOP0pI}xBn1a3JOwlY@BuUiI4lY@0|D>=0~7@ZNDK=F"
     "Gy?D-6a{z&Gy(81BnM~*1vCQiAOa)`cm^~B0q_t5Bn1n21~dZ!@Bjid3U~(vGy?Dd0Rtoj3wQ@K0|D>=0yGMU1~dZj00A@whzA8U0q_6<Gzw@O3N-K#0W<|TJPI`MFatCP"
     "JPJeu@IV1H3JeQG0|D@G19Src@Sp-j0|D^R0TcrP@bC};-~"),
    ("げ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L(hu3<U-l3={)E0&@aT0yGC03j`Pp3KRh#1C#;*GDHO!3<U-l3lst%Bt@hJ1_cBM"
     "90~;p925f}6a_d83zP;33j_)r1q2HW3lswo0Tc!}3=0$mXD9^(1vCXD0T2Nc1~?1~6b7gU6$(TGAOREyI1CCD2FM&F0|GDt6bCpA3KRy&925dj0u%>03<VSlY)C8=0#E`J"
     "2RIA`6a^|Z1~?1~1r!2M0u)FL1(XFi3<@LyPy!T43<Z=0I1CCD0$>6ZNDKu80|7u31vm@^6mS9*NDKu813&>31~?1_6mS9*NDKu80}v4cBnK!Q6a#Pq6i5sOgatSp6a#Pq"
     "6bCpA1#|{D910WyZ~_zuI1B|OCI?s?1rz~r0Tc%~3<@L%cpM581AqY(1~?1~Bn4P33nT%M6b3j93p6-93M2xc6a`ERGzL5i3N!<-0~8u1L<I{96+{BS0`xQk0nh<dBLV?b"
     "0|M|M5pV$#5%2&"),
    ("ご", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xa3K<tBnKD^1Q-ko6ag>+1N0;X7z_ml7z-2vFawlzBnKP{1qd7z"
     "127~OC%6j)3LFIl3k(Ys127Z?_!tEQ1vCXD0WcH=_$USyR02R01^7q|BohKq6b1ZT6a#=11uPp%B}yv{6a#=H1@vSCfb^sSZ~=q^fFTkS0)V8@A#edC6&4Ex6arx)6Ep%~"
     "0Tc&F2J|#w0Tc#U1=JNJU;z{ccn4M|C=3e}0&pbwNDK-T0dNBp2KYD(1r&e*Bnk}p7z_mj1CRnF1q&>wJQM?<0yG5*3)~A71F!*fbz}q30t56k0q_6;0>dH!U;"),
    ("ざ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@K6yH1{e$k2N(+!0^k7>6I2)s1qK)l6a&Blv<Daq1Q-ko6agRs)Fm_p7z_ml7z-2vAhZ`K2Sf)P3Izxp"
     "6aye6hFB*C1PUAl1Pcrc6aydw1O@mg1q1~&1tb9=0|W*5I0h9|0x$yv1^5_D1r!qkKm!!KSR5+_6mSC+DwPK~3<Xqh0`vzs21EjY12hE&7bq7NSOz2lkOL$K_!tHx0&oE&"
     "2Pj;a3<@LxU;`8fC>%>nNE{>qU=#&73=3oh3JV+<90ep`0Tc#E2BZZB2M7l=0Z;)H21o}5v;`On1r%Tb6b5LgC>#_6a3uIh3=0$ja03(u_&5v-6asJoBnlkpED96>fC4lM"
     "3;YWO6rciB6^bP^1F!)C^i%@i0RjWW6A}UNP(knj"),
    ("じ", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xKmvpVU;-2e7z+d#3<?whAOWNTU=#%y3<U-l3lst%0u%*C1r!2c"
     "0~7}w3Izxp6aydv6bCpA3lsui0Tc=x1q2HW3lsw&0u)FL3KRiw0~7@`1tb9=0u)FL3KRiw0h9tT0u)FL3KWn50uurOBLYAI6i5sO6mSyY0~AOM1r%TdBmx1j0~AOM1r$&L"
     "R09G5fCCgr3<VTW0TcyP0|8(I6i5sO6i@;b2M7iQGy`A*1O-S81r$&uI1CCD17HIL1xO496fgk;6a_d83lsui0|W&~3<V?;L<cAw3KRig0~A;XbOi@E93*f96lezqH3kPr"
     "910WzZ~_zu_!t}uBmr;%6b1MQECmz-kOLG4*enYL6a%0FBnljOObRpsumdCo3JZ)23N!-&&;nFtR08k-0R!X$0q`&Z5)(ud0s+t"),
    ("ず", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@DKxJ7z_ml7z`8xAOTbK2N(+k7z_#&0TA>AHU$I)7z_ml7z-2v00A_GHaH9g1P2@n"
     "1qd7z0{{UO2KXoo1PUAl1Pcrc6ax?x2KYDy1O+q&Bmoc<254MZ910a0Gy)(L1-uIfI2=m~6axY<6a^YJbO$I53v>ZM1C$jO6$dB`3uFUO0(1rkm<$UP12S+iBnKEgSPTmk"
     "0^kA^1}F>*B?dSQ3lsw20u)FF1ONmDI1CFE0^kA^2RH{N2S^MQ1K<G^1q{dx6a%mUR0Ru6SR51sumf}j8U_Uf2RIxQ1F!=m1#|@lI2;NT0<Zxj2FM%>B+vmQ2be4iBm&?9"
     "6a{EZ3M2#Y00R^Td<z9M1Mm<5Bsvvj0`M>b!~*bO17s5d0q~G9@Nf"),
    ("ぜ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vfN>xJ5+oQ51qK)l6a!!agaQBoR0kLf1Q-ko6ai4A0s~Y97z_ml7z-2vAOR8-1vUx="
     "R0jwQ1q25i3Izxp6ax@c21o@|2N(+k3LFIl3k(Ys0{{Y42S`^)1q1~&1tb9g0u&ecI0h9OGy)I;6!?e?3KRnZAOaMqOh`-$6ag>-6nIQ47bqMx6ag>-6f8&#3I$XJC>&Hk"
     "0u&Vl1vm@^WCbW3Gy?%Z0z?Hk3<VSh2POw7925h912hFV3<VSgcnk{^0+0a!6a_d81teH31r!3X6a_d81tbe>3M2yppcDl-3<V?w3M&c)WC4&A1xN<;1Okv01z4sR3k4Jb"
     "kOLI>7#tJ>paT>K_y`;n1E2vU4EPKS6augVBn$it6av6R1<Dl^0nh{VL;>Id1M~y~0`M?_-~"),
    ("ぞ", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v;87AJ7z_ml7z`8xU<33N2N(+k7z_#&0YC!uBn21@1qK)k6aqj46qYv#3<U%S90~;p"
     "925gU0~GiR1PUAl1Pcrc6azp56!-`Q1O+q&BmqDJ6gVuH3<`7tPy-ZP3l}JC3Pb|}KoJ8J3knr9222YI1$0mYlm!L{C<X<zKmlY01_x+HCm0M06hHwK1{e5P3<?xL0Tc%K"
     "7)%HZ3KT#A6b3jfNX!ZpP!tAS3kN713knsaP!tLr3kn4!2N(<r)B{iy6+{IGC=BEQP=r_obR`r6U;-o)6b6_FNDK-T0&o!!0Tc%490e566b0xU6a&x$6bcNu919cz&;cX`"
     "3(N`>0^kBf6<Q@U0q_F!6a(-e0RjW00}^l"),
    ("だ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vZ~=n>Fas1A3<U-l3={)!1C#<25)=m*3j`Pp3KRh_14Kn+0~7@q3<U-l3lst%0z?H!"
     "22>Li2OJ6o2pkjxAOaL72S_If3<VSe6bc*#1Pcrc6aydv6vzw(R0T8zBmp1-6xanMMN|SX0u*>W7#CO!1r!qkKmrsDSS%X{hztc3Z~_z+1~?20GzWML3KRig0W<|T3<@*{"
     "2z(0^0dN8&1}Gc_Gz%;{Dii{MBsdHUL=~h0Z~_zsI1CE(1OspZBnK!Q1#|-vK>`6_0VD=E3=1R$1{xFs5fTG50YCvH1vnf96etV|v;sf_6a`2O3ls%72Xqw_0zd;41vnf9"
     "6b49F7z_#&0YCvH1sEI)BnQY01r%TbBnB)r1;`8q1OspZBnu1$L<<a<925h90u%)bBmyJ_3#=3akW>Kx14IRC1tbEH0W<<20`vi(0~7*K0t1v20l)#UQJ?"),
    ("ぢ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vzyTx!5)l9c6c`Kz1{e$!1HhC66bBd!1Q-ko6agRs12iKP6@&#C3<U-l3lst%1C$3S"
     "2L@CJ90~;p925f}0~B>wB?biq3LFIl3k(Ys10Vww_$UPg1vCXD0U!bt_&5d?3Pb`h0u%>`%nKv~0zd&23miynD=HNv0$>3oB{&QV^Z{^01xN)H6($8#0|9^oBn4;(cn1X}"
     "1Aqb~2KXokBm!_G255{(3lsxzBuGpP3PlGv3<VScU;`8f7(5CEgg6Wf6aruY6b1|!3<|V3925d@Bper{1qL`A6asJq6a^GGS9lBy6asJoL<aaA1rz~*12hHLEDI!{5(5;t"
     "JPITNzycHt%nAi01JD5!1)3E^0^kAk6axY900Ptl0s-()k>C"),
    ("づ", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xkP#w-6bBd!1Q-ko6ag>+0u%HE1sDtk1{ezz0uTelHB<*23Izxp"
     "6axSPR0S3nh!+I}3LFIl3k(Ys0{{XP1qb*j1q1~&1tb9g0Tc%KNCpLD0w5FxcwC4JGy?)K0~8qSXbKbpPy!SSEDH)1bOi=j3={)U0TdPV21pDA6kwDSLIWg73<VTm12h8y"
     "0gwX}NDKuOa1sHq0Rj{SI2;8OZ~>ANR0cR46a!!Z^b`h23=0$jU;@My1_xLi1rz~b0VG$*91A3X0~7`L2rLB@0+1vJ*enYL6a%0F6b7hF3N!(*6a~Bs3I#L+0l)(kJUbc%"
     "WCGv<^aKL}@BjhC69NJ7FaaY%5%3@"),
    ("で", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@K6CH7z_ml7z`8xFacxK2N(+k7z_#&0T2Q7R0S9e1qK)k6ao+dB&B8r1P2@n1qd7z"
     "0}ufe2lyBZ1PUAl1Pcrc6ax?e6bJYy1q1~&1tb9w0Tc)LJPIX50w4ht2V7{J3M2ypFaZ<`92*J-1qLWA3kn5<0Z;)H6;uWoEDEFpU;%^%C>#Ye17d&z6eAP`C>#nT0`OoY"
     "2PhmQ0q|e}6a_d83lswIZ~_zuI1CCD0q}4F6j%x*V-y3>0~A;X!~(zr6lezqg%kt80u%@63<?whzyTBm=nMrE-~$u}47eN=1K<H91q(cA925ia0z?H03yc&3@Bje=gjEy*"
     "@E`#K<O1+u0TP1(Z~"),
    ("ど", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j-~n(H1{e$k2N(+!0&oEm10(}r0~8nx1qK)l6azp4lmbu!6bBd!1Q-ko6agRtWECV}6a^Rz1qK)k6apXu"
     "6a@ws7z_#&0WbjrBnKP{1qd7z10Vq;SPK*b0RjV53LFIl3k(Ys126*=21pDAgcSq@GzBC9Faac33Pc442Pg&wWCBnE6b48K6a@x&3<VS;0$>3oSQnTK3KRjL0u%<=JPQ;8"
     "paK*Hs7wnA1r!310we`!ObZGHR04njBnC)K3kq}t0+0g~1voqk1!MyP0k8oS1vnfF3S<KUArcb-Z~_ztI1CH)Bya*02S^6=BmrOo6llg53k4K#0u%@MNDKuOZ~+tr_(%)|"
     "1OtEr6bAS>3<U%OfB_^0EXX_*1CRnV1quu73lsyO0d$3A1Hb|U^h5#R0TLr5b0Psy"),
    ("ば", 37, 5, 32,
     "@L&N0Bmx5z0|D@W0i*%&a03(t1|$Xr6a(;Z6a^Rx1O^BU3KRkGU=#%y3<L%k3lswIU;`8w3<?Dp3<VT00fPZR14ITG3j_xk3KRh#1C%lYR0S9e1qK)l6aye6MU*B51P2@n"
     "1PB}j1OpHO6b3j91%w9}3j_rm1q2El6ax?e6b3j91q21C1q2l&1tbCx0u%=*925q)1{DegGy@<46bC3A6b9%F1r!4UFai_@C>#_9=nMrEPy!S<3=0$rTu4j>6i@>cI1CFU"
     "Wd|r6R8RvHI1CGv2Phmw15g7LI1CGv2PhmA69QlZ1O+$@3seOr2RIBQ0|H<J1O+$@3nT>xs6+!$0|W&)3=0$mC>(eP1_dMmKm!yw3=0$}Ja`-h6ahd36gUhE1O_+@0{{aD"
     "SR5o!0u)FL1O_+<1OfvGSPTmk15g4K2RIA_21qA3JPH&7Py!SOI1B{@s2mFg3k4JbPyrMMI1CB|1q^sB1vCS26a`EQBno^B1w;aHBsvvD1sWR)1!Mtm1N3AO0s(*lgaQEq"
     "17rgN@DZRv&;"),
    ("ぱ", 37, 4, 33,
     "@W27^@Bjh>Bm)BQzyovv@Q?!}1r`M)0q}4F6a`2I6a(;Z6a@$@C<+t;@K6F21_%rb3I`Yr6aydug8@JTL<a~A1r!Ge3<U%OAOn;#15^hXBnKP?1Op%>MU)l=1P2%g1qKKl"
     "6ax?e6b3j91%w9(3j_s7910Wy5CIehI1B{@1(*f|1xyMgAOaKzC>#_9s09=%1tb9=0u%=*925q)24n&-0u%=*925rF2MPrg0YCy2I1CFE3S3A`1r$&N6gUhEBxMIE98^#P"
     "6gUhElm{prL<3L*6gUhElm{pr6cYkq0|W&)3=32RCI>hSBm)9q0|W&)3=1R$2dG2?Py+-7I1CFE1t=VN2L=Ts0YC#3I1CFEC_H!^1rz~50~9z63j_u@3j+WH2Ur{=Py!T4"
     "3<L%^2Lu8G2UrXX6a!EK6bCpA1O`YaI6Mjz0#E`J2RIA`1gIPf1q%ff0Z;)H1~?1~1O*IuECn<Ja1;eh3M2}A3k5_1a3nevL<Jff3I${Va0B#Y5dr~#0fYhp0s~|N0`L)_"
     "LC^"),
    ("び", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v-~j>?Ap#^A3<U-l3={)EF%lER2N(+k7z_#&0T2W9R0S9e1qK)k6aoMOlm!+C3nT^?"
     "3<U%S90~;p925fp0u&}ESPUcvC<_D%90ddm3=0$k00I;Ts0<1e1vmu+1vCXD0RRCM2e=C)NCpLD0uTWd1}s=SBxnZ(Bm)8<0Tc=x3kNtX3koC$XbcJz0zecMBq$sU1w;o}"
     "910WxKvV}9913IySR5o!0yG9F3=1R!5fleFEDIC^U;z{bI1B|80uTWd2RIBH3KRig0u%>03?v`{6bCpA1vGF26i5sd10Vtv2RIB0Bm-~*1O-S86ayjy6bCpA3M2t=0|W(F"
     "1$0OZ3KRi=0~A;X1ylz(90e4R0u%;#H&_e{6a$a}B=`s%1r!3H0~7`5910|`0VD+r42V1mBm%$zGztrx3k4(s-~m(x8XFn~L;~;-0^|b$@IV3slmh|qpi%Gu"),
    ("ぴ", 37, 4, 33,
     "@W27^@Bjh>Bm)BQumJ;P0|D@m10)3&Gy(8%0~7^F1{4GEU;z{b2plL31r!0$0Rj^t0s|BW918{q7z-2vFfkGn#25@D2M7!l0}uoBR460|925fp0+a<72MZ(y7YYOi7zYIg"
     "2pkjw00I;yCs+(51{ezj1vo4U6afGN6bGmb3KRt>1q2FA3KRnn0Tc(g3nVxN1O+MuBmocs6b39<JS0d4WC0)n6bc**2RJMX3M2<u2O1OtKok`uC>#p~L<d+L3KRiAR0kLw"
     "3S<XZ93)TzGzKUP3nT*(6bCpg3lsxj0Tcx|3<VSd5CIeiI1C#K6aioY6bCpABp?A42RIA`G;jkHNDLGMAOaKzI1CCT18@Tb1xO4O10n+y2RIB0Bmr;(1O-?HbVv*e6ajz("
     "6j%oZR0lX51r(416b5)VSPTmk1CRkE_y`;Y6at_F6b0xU3M8-rBn1l$h&&1;0>A+@3JaVI1tbFC0aOJV8yW>f0`L$5<O2clKmr4l0|D@$QSbl"),
    ("ぶ", 38, 4, 33,
     "@ZbUP&;bJ!0|F!i@Sp*d1MrX}1_dMr1r!4CZ~+ts2n-4Y2M7!W6!35X6b2Xz1P2%j6ajz(6cZ8=P!t6i3<U-l3={)!0<<F}2N((k7z_mza03(t<OUcF1P2HV3lsuS0Tcx&"
     "7bYcC2pkm%925dj0u%=51_TNm6blRs6ar8K6!-`Q1O+q&Bmqzq1swPW1!MwH0W=i{2%H!!BqIS}0aOMU3ltS98wV^D1E2yV1qVn4gbW2F0-ymT1qWCLR0anK3M2ur0W=3_"
     "1|$b43?u=t0YrEQ6a_d66a%mW6bC3QNCy-LC=3M@0gwU|1t=T}1O`Y81O+$>6as(&BnK!Q1r!B13<U%SC=4WU0VD=E3<@*`C=3b&1}F>)6ai2HBn4OnGzKUP3j_r?3lsuC"
     "0VD-D90&&%1qKHw927VV6azp56a_dO3j_yv3=0%E3<VTG10)3~90ddhXdDU@2M8<*6ag>+12hL51r!BHEDIzHEDH)00#E`p3koz`3koy^3I#+0a07Hj)B}(MGy|jp12h8?"
     "0k8uU0ssONG!p_K5&`fK5%91"),
    ("ぷ", 38, 4, 33,
     "@X!J9@DKt6Bm)BQzySkf0|D@m0W=l`Bm?k}0~7{G1r!7DZ~+tr2plL31rz~r0~8Yy5l{jY2OJ9q2M7!c6aruZv?C-K3nT~}6arua6b0lM2P6m_6ar8I6a^?3CM85D1_cKk"
     "3lsuS0u%<=3Iql?ECmz+Py-bB1q2FA3KRoi6a^gE2NVS=1tbAb0W=i{2%H!U24n$X0aOMU3ltS98wVT<Gy;GEBn1aZ1%wO*Bm$rTBn1ap22=(I2nr+tumLm&Xa*z)C=4V4"
     "umMDP2NVT33KRpd0~7}+EJz0w2Pg~$6akO|6a^?83Iqm73j_r?3KRl>0VD?~90e2wI1B{@2Ph0AZ~-I+I1CCj1}F>)1O_M!3KRiQ0VD-j1vCaI3=0GWI13a4KmjBLI2;HE"
     "76k?eC>#_x3={)E0~7@~918>ocnk{^I1B|8Km#NNC>#X@251}#6bA?_3KRh_0RuD#90e2wNGuB^3oHu?6ar8JGz$teTnh>`1qua30&oL#Mbrb312hAq0s}My5&^IS6aoMO"
     "6EqV7AQA!a5E1aO"),
    ("べ", 38, 4, 30,
     "@Q?v80r1cQBoib8@Sp;e0`PzVBnAZ(1qKBa0q}4F6bA?l1q2ui6a(;Z0u%=r3IrGo1r+db0Tc!p3<L)l3lswIa03(=3<U-l3={+KZ~_zu2n-7Z7z_#&0k8rz0#FnM2pj|k"
     "2n-7p0+0c80x$y<3k(Yc1sn<#0e}KD6*L1N0VD-91tfq1Bn3DIBm)5u0+az@0RtokSO+u$5CJ0r0wV!n0yGAA2L&Vp0pJ2O1qY}FGy<>zL<Tr4Xa__BkOCwI2RJMmcm_lQ"
     "0bl|Y21pzW1r!B%2L(g}0YCv11~?oGR0ntm21Efs6a^S83nT+H2AB#Y0zd;42rLRD0}ulw1$Z0<6ahd26blRs1tbG70yGO)3=0$kPy!SS3N!*x0W<{+I1CCD0#E^D0e}NE"
     "3JeGw1r%TbL;|n^GzAMB6a#Pr6axX^12hE+6as(}@DKq5Q~~hd0RuGf@DKqL0Z;"),
    ("ぺ", 38, 4, 30,
     "@X!J9@Bje<Gy?(fzyWjv@Sp)C1r`M)1MrX}1~>-=6aw&Y0u%-a94HGU@NfeZ2pkFq7z_#&0q|fH1qciZ6a@$j3lstHU=#%y1{4Jd3=0$jumUs!Km!B?C<X-w910WxkO6c8"
     "AOaKzI4mTP0yGsg0}ufu3rqzR0)PS}1vmyI0|5X6Bn2uY18@NYBnDUqGy(tubOUe#GzNGF1tbFz12h8yU;;D+2dD)!0uT{!0YnBkENBNr0+0eE1_wAS8h8do0s&wG6b48f"
     "3k4Jfcn1YU0|7t*6b3jP3seVq2L?m|KokWSEDIz9GzORoBmzJK6bLK|Bm)owBn5aJ1rz~50u&1j3k4(tFak6SSPTmk15g4K3koy>PysXr3^)u56ar8IWC4H!Gzts|90e3$"
     "0Yn0@0yG5+925g^0~7-R-~%)T3KRl>67UcK15^R<-~j_P@bC};69G^"),
    ("ぼ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@E|cH7z_ml7z`8xKmv2L2N(+k7z_#&0U!hPL<JZO1qK)k6apY5MHCf=1q25i3Izxp"
     "6ayd>1vm@}1O}K31PUAl1Pcrc6ax?e6b3j91q24D1q1~&1tb9w0Tc!}3<U%R90)8(3<?zr1vCO60Tc%)925#02OA0o2PhmW1r!4UFai_@C>&G<1q1^II0sZv0u%=*925lx"
     "2N(tw21o@43KRoS0u%=*3=0$o=nNDCPy!S<3=0$o=nNDCPy!S<3=0$mTv$9515g4KI1CFk3Og4l919v015g4KI1CGv1}F>*L<3L)6gUhEL<JTH1_w9?L<3L)6gV6t1qTQ$"
     "Xa+<AKmrs8I1Cg9C@hEz1r!260u%>03=}vF1rY{V90e2sKmim7I1Cj?1p@&FC>#hJ6a!EJ6b3j91q4_ZI2;QM3lsui6a_d83IqiVcq|G86%+wr6a`ER6a@>63RG|d6dE-|"
     "1sWR~WCCyk^kfnP0+0h_0|Eg819Src-~q5vzy"),
    ("ぽ", 37, 4, 33,
     "@W27^@Bjh>Bm)BQumJ;P0|D@m10)3&Gy(8%0~7^F1{4GEU;z{b2plL31r!1B5HSK22OJ9q2N(+!0x$w|v=|H|2M7!l10VzRL?|Q&925f}Bt;Yzb_E0n7zYIg2pkjwAQS~S"
     "3<?AWhzkS-I4lYj0T2Nc1~?1_1O}J|1PV+F6aydu6b3j91q22h2rNhi1O+MuBmp1+6bC3A6bc&$8wv&oC=3c@0Wbm-2Phm=1_cBI1~>;)Py!SOC>#_81_u}h6$VHJ1_~4d"
     "Py!SOC=3e}2j~nG15g4KI1CFE2j~nG15g4KI1CFE1zcD>6a!EK6gUhEGzvQxC>#qK6a!EK6gUhElm;ja3q%7@0u(q53q%DL2L=Z?2Sfu<0u(qLBn1ZuENBKq0zd*32RIBA"
     "1}H3u3k4JcKmrs8I1Cgx3<VJeSR4fu0YCv12RIBBNCg7{1}Gc|925gk0Tc!}3<U&O7dRXX3=0$jU=#&73<?AV40tRG1QiqkU=#&R3ls$lj0#k60~8uHL<Jff8e{@+0`z1O"
     "0|Jl(WCH>L0t0jd0pJ0!QNR"),
    ("ガ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vumW=e00R^l3<U-l3={*P0+a&+6bBd!1Q-ko6ai2%1Ec{I1sDtk1{ezz0x$z)1xO49"
     "R0kXi1qd7z10Vr(1y}`C3LFIl3k(Ys10Vqu1y)!GMg;@~GzBC9AOREy_$USy3I#L*FaZ<?_*e`D6axZ40Tc)LSPTUO17HCZ3p{8%Xbc4e17HCZ3Off#96JX{3<U%OU;%Un"
     "I1CF!NDKu818{T(I1CF!NDKu81Arm}BuESjL`Vz;1OtEp0s|xlI2;8O0~AOM1q1_70RvP8NDK=^1vnf91Oq?;R0RfD3<g97I2;rMKmjBc2UrXk1~msr3=0$jP$UOvET|j`"
     "6ar8J6b4u<1q26pEF=M7BseS!1te%J1r!5t0u%>43k5_4C_D=VBmr;%6a^d$1vCRB3p@)2Gy#wU6a`cQ00I;R3KdiVpaN6_0x$!F0>A+z0|Eh10Yn1=0q_6;pds)"),
    ("ギ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vpaO#d00R^l3<U-l3={*90;B-~6bBd!1Q-ko6ag?n10+Qx5)=g(3<U-l3lst%ga$|q"
     "WCt7y1qd7z0}uj)23Q4D3LFIl3k(Ys0}uif24`4T1q1~&1tb9w0Tc%KI0gk|0x%Q>_(%)|6e9va0|W*5NDKuOfCCh4Sd0o30bl_G6m<tk40RL&V6+BE43q*;0<;EL1%v}o"
     "0Tcy?cvlMr6krqu_-G6T6kr1s_-G6Y6ai2J6bO8HYzq_uPy!U3SbPf<0#E|P2S^Kq15g3P21pEq0$>4>6a`2O1r!59@E`*eNDK-T0q}4F6bnoX6aw&Y0TcyV6a(;pqyzAP"
     "0+a#pkb$r"),
    ("グ", 38, 4, 33,
     "@ZbUP&;ld_0we<PpaPTw@Q@@11r!Aa1r!1BZ~+ts2n+=T2M7!l1MqMG6bBd!1Q-ko6ajz&gaa@X1sDtj2N(+!0)V6fAp;aB3I!Mp1r%@r6a_{Fga#N31P2HV3KRig0Tc#E"
     "280C&90djl3=0$jU;-2eNC$QW1Pcrc6dVc^0$?Qg6a_Q|Bwzs)1^5RgR03cF6bJYy3<V?u0bl|Y1vrd&3nXv?BnK!gduR*=6ar8JBnCJf1%yZ(1rz~510)7G91Da7NDK=k"
     "KmsHNNE`(e5(6X!NE`(e0zd*J2RIxG6axVRGzT~w3nX9zBnB893v>lo93%m710)6r90gPb23Q;g6a#<*GzSO;GzA6+XdDV80e}M}1_uZ?h%5>u0gwSC2iPnMBm%GkB)BXK"
     "1tbE{0~7{$JPQgm0^k88C~OM_Gy?(f00I;WJR1rHR08lYBnlOT0`O1+lmh|*@NfY{0}=u7&=K&U"),
    ("ゲ", 37, 4, 33,
     "@Q?xU@DKtd0s|BS0q~FmlmhT@0u%)X1r!AaB=B$p6c`Hx1sDnx0`Oo16c`K@7z`8xfCGdBAOaKz7z+d#3<?whU;?B95CIeg7z_jk7z-2vU;`9Z1tcRR7z_#p7z_mzU=#&N"
     "3<iV-2n-7Z2OJ6%U=#&d26Y4l90mjh90e3m0u%=51{4J(6%+$d0~81N2NebjL{I?~1^74&3nT(i0VD_bI1CFE0#E@Y1vrdYEDIC?KmsHMNE~$sI2;ue0Wbn21xOqUbO$&L"
     "3p4>RBn3zu3v>lI910Wz0zd;K2PiBB6aoPQBnLPgBwzs~1t=T^Bm*=DI2;NT0&oE&1qd7pbO%TrBmr;(GzJU?WCmCq3KRo?L<I;11SJLsXdDY90e}M(2KXEcBm$5DBnQYW"
     "3nT-u0u%<QJPITO&?IPF3N!=Y0u%;(3kn590`LJ81uGgAWCH>45ChZ#0q`&ZgaZ-*@NfYlA@Fb"),
    ("ゴ", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xKmzjvBnKD^1Q-ko6agRs^h5<13<U-l3lst%0u=QX6bBp%1qd7z"
     "10Vtv_!tWW3LFIl3k(Ys10Vtv_$UPg1vCXD0U!bt_&5d?R01#p6!=&S1r!qkKmru(Xbc4e18@Q)<p)R%1q1_d0rV6HNDKu81AqeK6bDEQ1q1`|Z~+ttNDKu81MqMH6bDEQ"
     "1q1_d0rV6HNDKu818@WM6bDEQ1q1_d0~GcLNDKu818@Tb1^8GD1q1_d0|W*5SPTUO18@Tb1^8GD1q1_d0|W*5SPTUO18@Tb1^jFU1Ospb6!mKq18@WMqyvESqyg}N0fGTg"),
    ("ザ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vPyvGi5CS747z_ml7z`8xPy>_#0b~al3j`Pp3KRh#5hPU<6BIQB1sDtk1{ezz0uTZ;"
     "1xO531{e$l1P2@n1qd7z0}ul=1z1!DC<_D%90ddm3=0$k5Ca4SCs=1V1q1~&1tb9w0|W*5NCp)O1vCO60|W*5cnk#;0|GDu1O@nb3<U%OPy+-73}|dvJOu;;Py-YS7Dx<A"
     "7Dx;W8WaOi12hFl3}gp53<@*@PyquZ1xO5JNDK-j0|9^(1vnfO6BGtG90e4x6a`#VNE{Rcuq0J91qV1B3KRmM0i*>6SR5n)paWDD76)h?3KRpd0wf2>910`>zyl-)m@En;"
     "0^kD_1$ZnA1tbFS03-$|ObZG$0`L$4Buonm1w;YxFas0{3kn5f0`O1)lmi0rfC5AV67awh5%6F"),
    ("ジ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=jfDynH1{e$k2N(+!0$@Y~5&>WX6c`Kz1{e$!15g5#0|77t6bBd!1Q-ko6ahd26cz<^0uUqx7z_ml7z-2v"
     "Km!yw2L=U10|7J#90~;p925gU6a{z(1tbC#1q2El1q2HW3lsw|0TcxcXdDy+0u%=Y1O+q&Bmp1-0~87iOc)Fc6aoVj7zPy@Gy)(3bOjm<910Wy6a`2O3KRnZFapFC6ao|m"
     "I2;8OPy!SOC>I6=R0AXjI2;rMPy!SOcnk$p1xO4E6ar8J6bEP=1r!4$2RIxB6ai2I6boDk98?B4919c!U;-3M8!SWyNE`(e0bl~81vCao910Wza01i@SR4x^0dS-R1_x*y"
     "3nT(?0VD-B7l<qiBm<BG6b9HV3M2!tB)BXK1tbH&0u%;#JPQgm0^k${I9v+_L;>&v6kH1m1ylm?5CRk`1#|-f@Gt?S0|Ei?U;{)G0s-)_A@Hy"),
    ("ズ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xKmqas0~7}s3j`Pp3KRh#0rW%#7z_ml7z-2vAOiGM2OJ6o2pkjx"
     "AOaKz_y`LG3LFIl3k(Ys10Vtv2lyBT1O+q&Bmp1-6bJYy1_fjSFai_@_(%#Q69Pa26bsB~3=1T10u<#2NE{?^0rUh0I2;NT1AqdPL<Tq<3M2vW5CH=;1~?oGBm(dN0RuDz"
     "2RIxHBm&R@0s~YANE{0!1E2yEbOwk-69QlZbOr~g24n+30W<{$7x)JT1vF431(+;&910WzPyr+cXgnGWSR5n)U;!itI6Mk83JfS53KRl>0wf4b3Umq#2plA!0~7@u3k5_1"
     "14If83KRmcBn4Ch0T2NLbOEpeWCCCT14IMR10(|hpaBCU0pJnv0RjPV"),
    ("ゼ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2va1v7j0YC#37z_ml7z`8xU;>l@Fai_@7z+d#3<?whPy>_$5+f7^7z_ml7z-2vPy+-7"
     "I1CG<2OJ6o2pkjx5CTL6NC#vk1PUAl1Pcrc6axSPR0UWTCrAYZ1vCXD0RRIO1ttgh2nH1jL;?^46!?e?Bm)8<0u=a&3<VScFai{)d{_($6ap{;6bE=b8yW=!1vnf96ag>-"
     "6bmd!90g<sC>#qUKmrsh6*vqFR0Rh(90e2tKmk+*I1CFk1_wwS3KRoiR0TK;3p58v910`>U;z>V0|W&)3=1>`C@cyj1F!=G1xO1-1{fR#L;|1#1O-@B2N(rZ0-ysFSO-N1"
     "7$*!16at_F6!;hn3KRjL0u%=L2n-4o0iXdS3-}BQ6u<){3;YTc&;v9D3X3`g6yO8&MDPIv^b`T`FcDHgkN"),
    ("ゾ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xfB^#p1CRm~2N(+k7z_#&0Z;-1Gy{MG6a^Rz1qK)k6apXt19Ssm"
     "0W=333Izxp6ax?gL<JWl15g4K1q2El1q2HW3lswY0yG8(C<i11Km!yA1q1~&1tb9g0wf1m2P6Y96a^Rt6&f@GAOj=^SO+8n5CIehI2;8O0|Gz;BnMarBm)2g6bCpQ6a#Pr"
     "BnMavBm)!$NDK=U0)PV~2RIxGL<cw=1r!0010)9sEDJ;hNDK=U1F!=m3mgShNE`|j0>A?#3S<XJ3=1TXL4*YdNE`(e0)PXw1qN6g3M7C5lm!L{XdDY90e}G{CKsq23nT)d"
     "0~7_wEDIz9umL0om^=z31JD8#1!znPGz0Jh6b2Yv3kpO6@BjfMJPQg1R09F<AOjR7bOHhJKmn8k0q}qWGy@U=@W2u9pa"),
    ("ダ", 38, 4, 33,
     "@Q?v80r1cQBoib8@Sp;e0`PzVBnAZ(1qKBa0q}4F6bA?l1q2ui6a(;Z0u%=r3IrGo1r(qHa{?d%6b2X!1P2%k6as(&lrtn43<U-l3={)^0whI*2M7!c1Q-ko6ajDp6j*fx"
     "1qd7j1_%rb6aruY6b0A?1Pcrc1O*%l6aioZ6b9G_6a_Q|Bwzs~_y;9a0Z;)X2KXop1tbFjPyr+bIGkt;6a!!aBn3De3WWwZ93(&iGzB;u3zP;Z919c!KmsHNNE`(e2L=T+"
     "1vnf96ahd26a`2e3KRz@2L%*3910WzU?c@7919c&$P6R{U;!it2pkI(1q{dwGy+fo0~7@u3q%IE3=1RyPy;jv24n`990e2uU?dd>1{Ee3m>dfvZ~_zs=xihbfCCf<xI7gK"
     "3knnikO340h&&4lbOE3P6bC453I&7$umThcOdARXR00740|W!m6a^X;bOQqLKm()$0s-(~0YnoL0r0>P@W2"),
    ("ヂ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vVDTgv3<U-l3={)E0rWHn7z+d#3<?whFaz{71sDtk1{ezz0x$y<)+Yr72OJ6o2pkjx"
     "Fai|#2nz%X90ddm3=0$kFai|#7zG3cGzBC9Fai|#C<YZ&0x$sr6r5O03nUW)FavaDNDK;O0zd)uSOs)I0TczsSO+!=1rz}=0Tc%Kcnk^@0Wbj+2Kaak3KRh_0Tc$Dcx(z3"
     "0Wbj+3anUs3KRh_0ptfb3=4z-K-2{|914U`0Rw~u1_wwS1r!590bl_nH;5bx6a(M_6b7gq3nT&XB#0~vBm?jO0~7~1ObZ1h1Mm<56b4)i3I#L+@Gukw8wwR<0`Ncsqyqx*"
     "U;$(U0s-)#0TL1LfB"),
    ("ヅ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@Iep*6c`Kz1{e$!13(c%19Srb0u%=r3j`Pp3KRhl0rV6C0~7@q3<U-l3lstn1C&Mz"
     "6azE|90~;p925f(0~9wK6bC2_3q%D33LFIl3k(Ys0}uif2Pg~+6bC2_3q%M71O+q&Bmoct6bC2_3ls(@3=1>`7zPy@Gy)(26b2{^3ls)83^WEf90e2u0x$s-1~?291vm^e"
     "2RIxQ17H*dI1D5x93%xu3=0$jU;`953?vIY1r!E290e2sU;-2e2rLB@3JVGaG)N2!6a#Pq6bdX01%wAU910WyfD{D^1*8T@3=1TX1Jnjc90e2tkOQ;@2S^+WB#;A?1qKIL"
     "91A1?kTfM02Z$UCBm$rUBnP-G3nT-;0~7_AJPITO;3NiUJPI@e@Bt(T7)%QaL;~;-0u%*23kn590|D?bBnky|0|D?*0)zts@Q?!}69NJ7&=K&E"),
    ("デ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vVDTgv3<U-l3={)E0`xQo7z+d#3<?whF!V$P7z_ml7z-2vAOREw_67w62OJ6o2pkjx"
     "AOREx_y`LG3LFIl3k(Ys10Vqu2KX2S1O+q&Bmp1+6bk$-3I${WAOQmu1^P+_Gy?)K1N6iLPy-b9b_x^&Py+-7_;?Hy15g751^9Rj6a!EL1O>ckToeOP0~EUlNGv-P15g9x"
     "2RIyL15g6g1vnfEWC36Tqy+~!91A2e0dNCU6$S@bECmz-zycHnxGV(}1K<M`28b*RGy&iNBxpPeGy(7c0~7`rObZG$0|D?50Tcy13kn590`Ncs6bcn&0s-()0)zts@Q?#E"
     "0|Ei?&;jtU"),
    ("ド", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vPyvDgPy-Yg3<U-l3={)Uqyazz6bBd!1Q-ko6ag>+qykVB1sDtk1{ezz0x$s-2S^MQ"
     "15g7L2OJ6o2pkjxFaZ<?NDLGMPyrMQ90ddm3=0$kFaZ<?NDLGMU;`8dGzBC9FaZ<?NDLGM0Z;*y0zd*32S^N50|F5M0Rj^O0V4uX0u%>Wqyqv0zycHpXcq<*gaZNrfC3Z;"
     "$Oje$WCCyk6bJYi2L=T+Z~_zu_&5v;Bya*02S_Za90e2tZ~_zuNDK-aENC1Q1Aqb)2S^Mw1qur+C=3b|0)PS(2S^Nb1qur+1rz~*0u%>G45S4L3lsy80u%>G3={(p0Rn^q"
     "kOCA3NDLGMKmh^+L;;Wj6j%%t1Aqb(0-ypESPT>c@NfbYY!n0Va03)-6a(;Z0;B@)Z~>$N@Q{J<Py"),
    ("バ", 38, 4, 32,
     "@Sp+k@E`&t0s|BS0q~#$lmhU80u%)X1r!AaB=CR(6c`Hx1sDnx0`PDH6c`K@7z`8x@NfbY2N(+k7z_#&0f0eLGZY0F3<L%k3lsuy1N0Oa3<?Dp3<VTm0^}7G1_%rb1P2@n"
     "6kq}r7AFe|6b48O1O*%l1O*%g6kq}rNDK-T1xO496a^#|6a!!b6i5sTBnL<flyCzSNDK-j1xO4e0|5dP0)P|+I2;8uSPB#ZzyTBnI2=R<NDL&v0u%-~3=0$k6a`2O1r!0W"
     "0~7~13<?wi0~A;b6a%0E6a_dO1rz}S6b48P1r(qI6b3jPBme;v1y~9c0)PP|NDK=U0}ulgSPT>cfCCf;I2;8O0T2Qd21pDA6aioZ6a`2eBp?A41y~Cd0#E}a2RIxG6ap{<"
     "6j%%-KmsHONE{?U0u%>G3<VScFeC*GI2;NT0zd&21vnfF6ap{<Gzu6T3nXA97(5CjFaZNJ1q&Pn6arua6bl>+3N!;y0RuD|Bya%~3JV290|9UW15^QkbOHge0yF}U12h8y"
     "@BtJ9paBB}0|Af"),
    ("パ", 38, 4, 32,
     "@X!J9@DKq5Gy?(fzyfpv@Sp-D1r`M)0`PzVBnLPLBmwYn0~7}=C<_z=@Ng6b2pkFq7z_mzfI(6-6b1+k3KRwi3<?x*1M~z27zGpt2n-4oU;^Y71O_Mt1_&Gl6kq}r7AFe|"
     "6b3j91q25;919c!U;-3K3<?wlNCyN33p@)X0bm0ZNDK-j2S^GODg`70a03)b3<@L#NDOoWfD{Ed90fF33Pb||fB_T+I2=R<NDL$aumThYI1CFE0~7^F3<VScumcnaI1CCD"
     "0s|CS3lsyO0Tcx|90e2s0u%;F3<VUR0~7{093%h%6a`oc6as(&BuESk6ax?g6j%%t1Aqe*1~?oA6af$d6b48P1rz~b0~7^F93&tC6a`od6ar8KBnLPg3KRk`0~A;cBtQZr"
     "2S^+wKmrs8NDKuO0Wc&53^*JL6aqj26a_dO3lst{12hU491A31Bp5sjBrpL3GzAMB1r!2c0~8A!3koy?Pyqup8YFN56bcIkL<0eE0RvP4fOG-@umUs!kOMRW0`LJ81E2u|"
     "1Oow("),
    ("ビ", 37, 4, 32,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xKmvmSU;-2e7z+d#3<?whAOfUt6a^Rz1qK)k6apXu6jdZ}0~7}w"
     "3Izxp6aydv6i5sT6hILI0~87z1q2HW3lsw&0u)FL3KS9(bOkg8Bmp1-6i5sTv;_uq0x$v;SO!ED76&*B6f*)q0u)#`s0<{40u=a23<?wiZ~_$gI2;QU18@Qqn7j)G6aioY"
     "6i9q48WmIlU;-3K3=1XX18@QqNDK<}6axWZ0u)FL3iKocU;-3a2J|#w0u*QlbtWea3lsxj0u%@MNDK-T0bl_X2KYz}3KRig0Tc!JNDKuOfCCf;4EQ`01AqY}1q=KP8x#YO"
     "0z@TBMPve?0rYgx0RjWGGZFz{"),
    ("ピ", 37, 4, 32,
     "@W27^@Bjh>Bm)BQumJ;P0|D@m10)3&Gy(8%0~7^F1{4GEU;z{b2plL31r!1BPy!SO918{q7z-2vFam=CU;-2v3?v5#3={((0;FI96euJI925f}0u)swU;-2e7zYIg2pkjw"
     "AOaLf3<?xL5dstiI4lYj0U!btNDK-T5))(!ObQeOFai`v3<}f*Dg`6~Fai`<21FGW2Pg()0YCy2SU0E)Gy-4(6!=IC3KRlx0u=Z-919c!Z~_#VybA>s0bl|YNPH_A6;uIW"
     "0u)FL3nk<OZ~_!a3<~rV0|8(H6i5sT^dtjd0u)#V^fX`s6lex@CMOIF6a!!a6bJZ73<?whU;z{c_(%*26aioX6b1N53<VT`0~7`f_&gK?fB_^03;YZl6a$a~L?uc^WCEZ8"
     "^mNbx0t2)&5&>W"),
    ("ブ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2v@L&TJ7z_ml7z`8xK=Kj;6bBd!1Q-ko6agRu^h5<13<U-l3lst%^kfGd3Izxp6ayd>"
     "2KX2X1PUAl1Pcrc6ayd>2KXoi1O+q&Bmp242KYDz6;uK+6bATM3<V?u0zec7{Addl17H*iEXxN-93)`$G)N2!Bwz#d6b3jP1r!2svI8^*I2;Qk@DKq4L<dM51r!3X5fTGb"
     "1y~#k6a#<)1EdBASR4u@0dN6?1qKIr91A1@fB_^078jT-3nT-eBnHSV3M2!t0VD^QEDHrB1JD8#1!z1A1vCQi0~7`rTnYs=0|D>=0VF&N3I$XG@Gt@t1quaZ0|M}1gaZNr"
     "@PGm|0|Ei?&;bGg@Q?"),
    ("プ", 37, 4, 33,
     "@W27^@Bjh>Bm)BQumJ;P0|D@m10)3&Gy(8%0~7^F1{4GEU;z{b2plL31r!1BPy!SO918{q7z-2vF!B-u6c`L72M7!l10VzRL?|Q&925f}^i&5J2L%QQ925c|6bASR3j_r?"
     "ED96>AQT4p7zG3hObQeOFcb#(C<O!sDg`6~Fcb#(I0j?^Kokc2SO*FuU=#{0%LhmtBw+M3NDK=kU<33N1~?oA6asLv12hIW91A4y5CH;22S^+R6augj5(88PSR4uz1Aqbp"
     "qy`6A910`>Z~=q`1_yW?3nT)70VD+$7nm#yBm<x%2FNT5Bm=MkBnOx*3k4(t&;k?%XgmuAGy?Dg6b2Yv3I#L+0q_6;Bs>cW1ylm?Fai_>3I${X0`Opj0|Ei?fC4lF0s-*Q"
     "0RjQ=kN"),
    ("ベ", 38, 4, 31,
     "@Sp+k@E`*u0s|BS0q~%t0q}qV6a@w(1qKuY@PGpZ1sDqi1sDnx0q}4G1O*rj1qK)k6a(;Z0u%=r3I!Mp1r+db0Tc!p3<L)l3lsvd0U`ll0~8nx3I!Mp6a%0GL<0dp0u%=v"
     "3Iqro1r&e*gaSYm1snwg3LFI#Z~-(12L?0)0U!bt6(j{D0$>3o1xN-o0w4o~17HFq1!xBaBm*D<69NGv0$>6p1(*di0q_GP2Dk?_1Hb_TBnIdOGy#wSGzUmLcm^~B0dNBp"
     "1qVnR3k3uPhy^qPU;`8fNE{192Y3fW0zd*31~?oFWCn-^Gy^~+7%U1T0|5gh1&9m<BtQZb2P_370w4k;1qWCh3KRoC0Tcxs1tbDM0W=0k3=1RyPy-YU1tbDs0RtokC>#Y8"
     "0$>6Z1tbBG10)3)3=1T10Ym|?0yGN@1r!2+Gy%{7Gzt_0kO30`@Bjlu0`TwxH1O~c0TTgW"),
    ("ペ", 38, 4, 31,
     "@X!J9@DKq5Gy(zezyovv@Sp=E1r`M)0q}qV6a@!31|;x+BnK=g3KRnHU;z{c2pkFq7z`8x@L&NH2M7!W6b1+k1r)FWA^}hW6bBdu6b2jx6rck{0|77r6b2Xv1qKKl1q1_t"
     "0fYiDBuE?!6asJoGzJF-Gy?$;0u%*I3nT$x0VD-T1~dW?10*U1Bm!UpBn4;(1tbFy19Spl0we{P1vCKw0s}My0bm0p2Dk?_10WG_0Rtok=mj(ZkO4FYNIZB3Gy?%}0~7@Z"
     "NE{0V1O<o%Gy-4)6bDEg3q%Ka2Sfru0u%-~913Ixhz2wRKqMF}3M2yo10)5A3<V@W0u%=<1tbC>0we_oSR4uz13&>31snw=0zd&Y21pDGBmqzZ6buC<0$>3HBnBuP1r!2c"
     "0u%)#0gwYE1sDtqBya&l0k8rz3k(Gm0)R9D&;c|G6a$a}69Mo514IJw@B%dO@DKqL0bl"),
    ("ボ", 38, 4, 33,
     "@ZbUP&;bJ!0|F!i0q~Fkr0|df6a@w(1_cxX@PHHr7zzXi2n+=j@PHHs7z_jl7z-2v&;bHd0s#XQ7z_ml7z`8xP+<a;0~7}s3j`Pp3KRh#0rXS_7z_ml7z-2vAhcLi2OJ6o"
     "2pkjxAQT0LSVja290ddm3=0$kAQT4pI0Xa+GzBC9AQT4pNCp*D0x%Q?_*fhy69PaK27FkY6asJ*1$zfL9D52B0&uiA9Hatp0yG5{6%;re6crW)Bm<BE0~7`*3=0G}90UhA"
     "3KRpdBq$sO1UMW71~?2PpaT>JC>#_x927_j6a#<(BsdHU6gV6d2RIBQ0bl_n1}Gc_6gV6d1xN-Y0Z;=J1vnfeI2<GgNCgxFKmrs6I2;ND1_wACBnCJf1r!1>0~7@dC=3e}"
     "2S^+=2M8<+1r!4?0W<~(90e2xNDK=!1uP0Q0YCu*Bn2BJ1}H2FL>mPp0|9UXbOlTcBm!gtpaFC$1vCNx14IGP10(~40}ufu1MmP65o7}aFaZ+qU@`DO"),
    ("ポ", 38, 4, 33,
     "@X!J9@DKt6Bm)BQzySkf0|D@$10)3&Gy(8{0~7^F1{4GEZ~+tr2plL31r!0m0RmG30Rj{U918{q7z-2vKw$#J7z`u_2n-YhAOZALC?p3Q6ayf%SVRXH2L%QQ925c|6a|J@"
     "HUtGYED96>AQT4pC<O!xObQeOFcb#(I0Xa+Dg`6~Fcb#(NCsp9KokaiSd0rK0$>ycdj~iidkPc+aI`oaqylgPGzAtF6gV6d6&3{~1CRj&6b2{^3j{bE1P3?@6a%m%C>#X@"
     "I2;59I1D790~7`*927Vl6i5mb1AqY}I1CFEI2;rQI1D5KU;!isC>#Y8I2;rONCqSUPy-YNI2<H693%%w1r!570u%)}90~*m2RIxg1~?oA6ap{<6a@<?3=0$oNE|c=2rLT)"
     "6az2;GzJJ91r!EI3=1>`EDAIMKmh|J1sfy=C@cy@8wDf-0dN9z1xyPh0%QW90dy(_Gy(tvL;=tPBm;y45CJ3u@Bk7KWCH;(0TS?FG4Mb"),
    ("ヴ", 37, 4, 33,
     "@X!J9zySjk0|F!i0q}qUr0{?P6a@w(1_cxX@Ng6b7zzXi2n+=j@Ng6c7z_jl7z-2vumO`K7z_ml7z`8xumi*g7z+d#3<?whAaf*TGzAz81qK)k6ao+elm%D^L<bxS1qd7z"
     "0}ulgbp~iP1PUAl1Pcrc6ax?g1O@mw1q1~&1tb9w0|W*5NCp*D0w4nf1^9RcBm)940|W&~yl4ys6ahd31O-S83z`N8I2;8OPy+-7NDKv}2RIxQ15g751xO49q(}@46ar8K"
     "1O-S81r$Lf1~?oA6ai2J1O;3L6d(ZuBuESk6a!!b6jdYv0s}M$I2;8O0$>941qV1B3nYL8#03UOEF=Pe0yISy2WTt>6a$a}B<L&!BmtlU6a~0E1tbB$BnOB*3N!)G0u%*E"
     "TnYs=0q`Vj3kn591Mm<66bcI(6=VYe@E`%i0s-()17rgd0q~GP@Nf"),
)}
