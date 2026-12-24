"""2026-12-24 owner: "The Gold Breakout pending stop orders still count toward the 2.5% open-risk cap ... change only this rule to count them as 1 not 2 please".
Gold Breakout QL Together places a buy stop AND a sell stop; a fill cancels the other, so at most one can ever become a position. Guard change (FTMOExposure only):
pending orders of magic FTMOOcoPairMagic (default 26120301 = Gold Breakout QL) count per symbol as max(buy-side risk, sell-side risk) instead of the sum, in the total cap,
the symbol cap and the daily reserve. Every other pending order and every open position counts exactly as before. FTMOOcoPairMagic=0 restores the old sum."""


def sub1(s, a, b):
    assert s.count(a) == 1, a[:120]; return s.replace(a, b)


def guard(g):
    g = sub1(g, 'input long   FTMOStopOrderMagic=0;',
             'input long   FTMOOcoPairMagic=26120301;   // 2026-12-24 owner: this magic\'s buy + sell stop pair counts ONCE (larger side) in the open-risk caps; 0 = sum (old)\ninput long   FTMOStopOrderMagic=0;')
    g = sub1(g, 'bool FTMOExposure(const string symbol,double &total,double &same,double &reserve) {\n   total=0;same=0;reserve=0;\n',
             'bool FTMOExposure(const string symbol,double &total,double &same,double &reserve) {\n   total=0;same=0;reserve=0;\n'
             '   string pk_s[];double pk_b[],pk_x[];   // 2026-12-24: per symbol buy / sell pending risk of the FTMOOcoPairMagic pair\n')
    g = sub1(g, '      double ol=ou*ov;total+=ol;if(os==symbol)same+=ol;reserve+=ol;   // exact loss at the stop\n   }\n',
             '      double ol=ou*ov;\n'
             '      if(FTMOOcoPairMagic>0 && OrderGetInteger(ORDER_MAGIC)==FTMOOcoPairMagic) {   // 2026-12-24: only one side of the pair can fill\n'
             '         int j=-1;for(int q=0;q<ArraySize(pk_s);q++)if(pk_s[q]==os){j=q;break;}\n'
             '         if(j<0){j=ArraySize(pk_s);ArrayResize(pk_s,j+1);ArrayResize(pk_b,j+1);ArrayResize(pk_x,j+1);pk_s[j]=os;pk_b[j]=0;pk_x[j]=0;}\n'
             '         if(omt==ORDER_TYPE_BUY)pk_b[j]+=ol;else pk_x[j]+=ol;\n'
             '         continue;\n'
             '      }\n'
             '      total+=ol;if(os==symbol)same+=ol;reserve+=ol;   // exact loss at the stop\n   }\n'
             '   for(int q=0;q<ArraySize(pk_s);q++){double ol=MathMax(pk_b[q],pk_x[q]);total+=ol;if(pk_s[q]==symbol)same+=ol;reserve+=ol;}   // 2026-12-24: the pair counts once\n')
    return g
