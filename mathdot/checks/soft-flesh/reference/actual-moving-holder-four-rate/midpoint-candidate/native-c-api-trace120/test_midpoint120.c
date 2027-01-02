#include "midpoint120_c_api.h"
#include "midpoint_c_api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
static size_t checks=0;
static uint32_t step=0;
static void ck(int v,const char *s){ ++checks;if(!v){fprintf(stderr,"REFUSED step=%u checks=%zu %s\n",step,checks,s);exit(2);} }
enum{D=MDMP120_DOF};
static int same(const double*a,const double*b){return !memcmp(a,b,D*sizeof(double));}
static void read_exact(const char*p,double *a,size_t n){FILE*f=fopen(p,"rb");ck(f!=NULL,"open packet");ck(fread(a,sizeof(double),n,f)==n&&fgetc(f)==EOF,"length");ck(fclose(f)==0,"close");}
static void write_row(FILE *f,const double *q,const double *v,const double*m){ck(fwrite(q,sizeof(double),D,f)==D&&fwrite(v,sizeof(double),D,f)==D&&fwrite(m,sizeof(double),D,f)==D&&fflush(f)==0,"persist actual prefix");}
static void committed(mdmp120_handle*h,const double*q,const double*v,uint32_t expected){
 double a[D],b[D];uint32_t r=999;ck(mdmp120_read_committed(h,a,D,b,D,&r)==MDMP120_OK&&r==expected&&same(a,q)&&same(b,v),"exact committed data");
}
static void stats_ok(mdmp120_stats s){
 ck(s.abi_version==1&&s.iterations==1&&s.backtracks==0&&s.residual_N<2.9575e-6&&s.evaluations>0,"one Newton residual gate");
 mdmp120_geometry a[2]={s.endpoint,s.midpoint};for(int j=0;j<2;j++)ck(isfinite(a[j].volume_ratio)&&fabs(a[j].volume_ratio-1)<=.03&&a[j].min_J>.05&&a[j].max_skin<1.4&&a[j].max_dome<1.4&&a[j].min_z_m>0&&a[j].max_slide_m<=.0325,"original geometry");
}
static int stats_equal(mdmp120_stats a,mdmp120_stats b){
 return a.abi_version==b.abi_version&&a.iterations==b.iterations&&a.evaluations==b.evaluations&&a.backtracks==b.backtracks&&a.swaps==b.swaps&&a.residual_N==b.residual_N&&a.max_linear_residual_N==b.max_linear_residual_N&&!memcmp(&a.endpoint,&b.endpoint,sizeof(a.endpoint))&&!memcmp(&a.midpoint,&b.midpoint,sizeof(a.midpoint));
}
int main(int argc,char**argv){
 ck(argc==5,"seed bounds primary sibling paths");
 double seed[3*D],bounds[MDMP120_BOUNDS_COUNT],previous_q[D],previous_v[D],q[D],v[D],m[D],sq[D],sv[D],sm[D];
 char err[MDMP120_ERROR_MAX];mdmp120_stats s,t;mdmp120_handle*a=NULL,*b=NULL;
 read_exact(argv[1],seed,3*D);read_exact(argv[2],bounds,MDMP120_BOUNDS_COUNT);
 ck(mdmp_abi_version()==1&&mdmp120_abi_version()==1,"old/new separate symbols link");
 ck(mdmp120_create(seed,3*D,bounds,MDMP120_BOUNDS_COUNT,&a,err,sizeof(err))==MDMP120_OK,"primary create");
 ck(mdmp120_create(seed,3*D,bounds,MDMP120_BOUNDS_COUNT,&b,err,sizeof(err))==MDMP120_OK,"fresh sibling");
 FILE*fa=fopen(argv[3],"wb");FILE*fb=fopen(argv[4],"wb");ck(fa&&fb,"fresh prefix output");
 memcpy(previous_q,seed+D,sizeof(previous_q));memcpy(previous_v,seed+2*D,sizeof(previous_v));
 for(step=1;step<=MDMP120_MAX_STEPS;step++){
  committed(a,previous_q,previous_v,step-1);committed(b,previous_q,previous_v,step-1);
  ck(mdmp120_prepare(a,step+1,1./60.,err,sizeof(err))==MDMP120_STATE,"skipped step refusal");
  ck(mdmp120_prepare(a,step,1./30.,err,sizeof(err))==MDMP120_INVALID,"wrong dt refusal");
  ck(mdmp120_commit(a,step)==MDMP120_STATE,"commit without candidate refusal");
  if(mdmp120_prepare(a,step,1./60.,err,sizeof(err))!=MDMP120_OK){fprintf(stderr,"prepare diagnostic: %s\n",err);ck(0,"native solver refused");}
  committed(a,previous_q,previous_v,step-1);
  ck(mdmp120_prepare(a,step,1./60.,err,sizeof(err))==MDMP120_STATE,"duplicate prepare");
  ck(mdmp120_commit(a,step+1)==MDMP120_STATE,"wrong commit step");
  ck(mdmp120_read_prepared(a,q,D,v,D,m,D,&s)==MDMP120_OK,"prepared state");stats_ok(s);
  ck(mdmp120_read_prepared(a,sq,D-1,sv,D,sm,D,&t)==MDMP120_INVALID,"bad output count");
  for(int i=0;i<D;i++){double mid=previous_q[i]+.5*(q[i]-previous_q[i]);ck(mid==m[i]&&fabs(v[i]-(2*(q[i]-previous_q[i])/(1./60.)-previous_v[i]))<=1e-12,"true represented midpoint velocity");}
  if(step==60){
   ck(mdmp120_discard(a)==MDMP120_OK,"discard");
   committed(a,previous_q,previous_v,step-1);
   ck(mdmp120_read_prepared(a,sq,D,sv,D,sm,D,&t)==MDMP120_STATE,"discarded scratch absent");
   ck(mdmp120_prepare(a,step,1./60.,err,sizeof(err))==MDMP120_OK,"designated redo");
   ck(mdmp120_read_prepared(a,sq,D,sv,D,sm,D,&t)==MDMP120_OK&&same(q,sq)&&same(v,sv)&&same(m,sm)&&stats_equal(s,t),"designated retry exact");
  }
  ck(mdmp120_prepare(b,step,1./60.,err,sizeof(err))==MDMP120_OK,"sibling prepare");
  ck(mdmp120_read_prepared(b,sq,D,sv,D,sm,D,&t)==MDMP120_OK&&same(q,sq)&&same(v,sv)&&same(m,sm)&&stats_equal(s,t),"fresh sibling exact");
  committed(b,previous_q,previous_v,step-1);
  ck(mdmp120_commit(a,step)==MDMP120_OK&&mdmp120_commit(b,step)==MDMP120_OK,"commit exact target");
  committed(a,q,v,step);committed(b,sq,sv,step);
  ck(mdmp120_commit(a,step)==MDMP120_STATE,"duplicate commit");
  write_row(fa,q,v,m);write_row(fb,sq,sv,sm);
  memcpy(previous_q,q,sizeof(q));memcpy(previous_v,v,sizeof(v));
  printf("ACCEPT step=%u residual=%.17g iterations=%u backtracks=%u checks=%zu\n",step,s.residual_N,s.iterations,s.backtracks,checks);fflush(stdout);
 }
 ck(mdmp120_prepare(a,121,1./60.,err,sizeof(err))==MDMP120_STATE,"step 121 refusal");
 ck(mdmp120_commit(a,121)==MDMP120_STATE,"step 121 commit refusal");
 committed(a,previous_q,previous_v,120);
 ck(fclose(fa)==0&&fclose(fb)==0,"close traces");mdmp120_destroy(a);mdmp120_destroy(b);
 printf("TRACE120_CORE_PASS steps=120 checks=%zu\n",checks);return 0;
}
