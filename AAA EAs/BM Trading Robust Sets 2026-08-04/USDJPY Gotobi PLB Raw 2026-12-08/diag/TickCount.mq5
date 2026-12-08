// diagnostic: ticks received per hour (server = UTC) in the tester, printed as DIAG lines
int cur=-1; long n=0; datetime h0=0;
void OnTick(){ datetime t=TimeCurrent(); int hk=(int)(t/3600); if(hk!=cur){ if(cur>=0) PrintFormat("DIAG %s %I64d",TimeToString(h0,TIME_DATE|TIME_MINUTES),n); cur=hk; n=0; h0=(datetime)(hk*3600);} n++; }
void OnDeinit(const int r){ PrintFormat("DIAG %s %I64d",TimeToString(h0,TIME_DATE|TIME_MINUTES),n); }
