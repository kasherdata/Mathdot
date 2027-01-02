#include "midpoint_c_api.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static unsigned checks;
static void ck(int ok,const char *label){++checks;if(!ok){fprintf(stderr,"REFUSED %s\n",label);exit(2);}}
static void read_exact(const char*p,double *a,size_t n){FILE*f=fopen(p,"rb");ck(f!=NULL,"open pinned packet");ck(fread(a,sizeof(double),n,f)==n&&fgetc(f)==EOF,"exact pinned packet length");ck(fclose(f)==0,"close packet");}
static int same(const double*a,const double*b){return memcmp(a,b,MDMP_DOF*sizeof(double))==0;}
static double maxdiff(const double*a,const double*b){double d=0;for(size_t i=0;i<MDMP_DOF;++i){double x=fabs(a[i]-b[i]);ck(isfinite(x),"finite comparison");if(x>d)d=x;}return d;}
static int stat_same(mdmp_stats a,mdmp_stats b){
 return a.abi_version==b.abi_version&&a.iterations==b.iterations&&a.evaluations==b.evaluations&&a.backtracks==b.backtracks&&a.swaps==b.swaps&&a.residual_N==b.residual_N&&a.max_linear_residual_N==b.max_linear_residual_N&&
 a.endpoint.volume_ratio==b.endpoint.volume_ratio&&a.endpoint.min_J==b.endpoint.min_J&&a.endpoint.max_skin==b.endpoint.max_skin&&a.endpoint.max_dome==b.endpoint.max_dome&&a.endpoint.max_principal==b.endpoint.max_principal&&a.endpoint.max_all==b.endpoint.max_all&&a.endpoint.min_z_m==b.endpoint.min_z_m&&a.endpoint.max_slide_m==b.endpoint.max_slide_m&&
 a.midpoint.volume_ratio==b.midpoint.volume_ratio&&a.midpoint.min_J==b.midpoint.min_J&&a.midpoint.max_skin==b.midpoint.max_skin&&a.midpoint.max_dome==b.midpoint.max_dome&&a.midpoint.max_principal==b.midpoint.max_principal&&a.midpoint.max_all==b.midpoint.max_all&&a.midpoint.min_z_m==b.midpoint.min_z_m&&a.midpoint.max_slide_m==b.midpoint.max_slide_m;
}
static void geom(mdmp_geometry g){ck(isfinite(g.volume_ratio)&&fabs(g.volume_ratio-1)<=.03&&g.min_J>.05&&g.max_skin<1.4&&g.max_dome<1.4&&g.min_z_m>0&&g.max_slide_m<=.0325,"original geometry gates");}
static void stats(mdmp_stats s){ck(s.abi_version==1&&s.residual_N<2.9575e-6&&s.iterations<=39&&s.evaluations>0,"original residual and iteration gate");geom(s.endpoint);geom(s.midpoint);}
static void committed(mdmp_handle*h,const double*q0,const double*v0,uint32_t rv){double q[MDMP_DOF],v[MDMP_DOF];uint32_t r=99;ck(mdmp_read_committed(h,q,MDMP_DOF,v,MDMP_DOF,&r)==MDMP_OK,"read committed");ck(r==rv&&same(q,q0)&&same(v,v0),"committed bytes exact");}
static void prepared(mdmp_handle*h,double*q,double*v,double*m,mdmp_stats*s){ck(mdmp_read_prepared(h,q,MDMP_DOF,v,MDMP_DOF,m,MDMP_DOF,s)==MDMP_OK,"read prepared");stats(*s);}
int main(int argc,char**argv){
 ck(argc==5,"input reference bounds audited native paths");
 static double input[MDMP_INPUT_COUNT],ref[MDMP_INPUT_COUNT],bb[MDMP_BOUNDS_COUNT],copy[MDMP_INPUT_COUNT],bc[MDMP_BOUNDS_COUNT],audited[MDMP_INPUT_COUNT];
 static double q[MDMP_DOF],v[MDMP_DOF],m[MDMP_DOF],q2[MDMP_DOF],v2[MDMP_DOF],m2[MDMP_DOF];
 read_exact(argv[1],input,MDMP_INPUT_COUNT);read_exact(argv[2],ref,MDMP_INPUT_COUNT);read_exact(argv[3],bb,MDMP_BOUNDS_COUNT);read_exact(argv[4],audited,MDMP_INPUT_COUNT);
 ck(mdmp_abi_version()==MDMP_ABI_VERSION,"ABI v1");
 mdmp_handle*a=NULL,*b=NULL,*static_h=NULL,*bad=NULL;
 char err[MDMP_ERROR_MAX];char tiny[4]={'x','x','z','z'};mdmp_stats s,s2;uint32_t rev=999;
 ck(mdmp_create(input,MDMP_INPUT_COUNT-1,bb,MDMP_BOUNDS_COUNT,&a,tiny,2)==MDMP_INVALID&&a==NULL&&tiny[1]=='\0'&&tiny[2]=='z'&&tiny[3]=='z',"bounded tiny error and invalid length");
 ck(mdmp_create(input,MDMP_INPUT_COUNT,bb,MDMP_BOUNDS_COUNT-1,&a,err,sizeof(err))==MDMP_INVALID&&a==NULL,"bounds length");
 memcpy(copy,input,sizeof(input));memcpy(bc,bb,sizeof(bb));
 ck(mdmp_create(copy,MDMP_INPUT_COUNT,bc,MDMP_BOUNDS_COUNT,&a,err,sizeof(err))==MDMP_OK&&a!=NULL&&err[0]=='\0',"create copies input");
 copy[MDMP_DOF]=NAN;bc[0]=NAN; // mutation by caller cannot affect owned native state.
 ck(mdmp_create(input,MDMP_INPUT_COUNT,bb,MDMP_BOUNDS_COUNT,&a,err,sizeof(err))==MDMP_INVALID&&a!=NULL,"live output handle cannot be overwritten");
 committed(a,input+MDMP_DOF,input+2*MDMP_DOF,0);
 ck(mdmp_create(input,MDMP_INPUT_COUNT,bb,MDMP_BOUNDS_COUNT,&b,err,sizeof(err))==MDMP_OK,"independent sibling");
 ck(mdmp_commit(a)==MDMP_STATE,"no pending commit refuses");
 ck(mdmp_prepare(a,1./30.,err,sizeof(err))==MDMP_INVALID,"non-60Hz refusal");
 committed(a,input+MDMP_DOF,input+2*MDMP_DOF,0);
 ck(mdmp_prepare(a,1./60.,err,sizeof(err))==MDMP_OK,"first release scratch prepare");
 committed(a,input+MDMP_DOF,input+2*MDMP_DOF,0);
 committed(b,input+MDMP_DOF,input+2*MDMP_DOF,0);
 prepared(a,q,v,m,&s);
 double dq=maxdiff(q,ref),dv=maxdiff(v,ref+MDMP_DOF),dm=maxdiff(m,ref+2*MDMP_DOF);
 ck(dq<=1e-6&&dv<=.00012&&dm<=.5e-6,"predeclared empirical first-step tolerances");
 ck(same(q,audited)&&same(v,audited+MDMP_DOF)&&same(m,audited+2*MDMP_DOF),"actual wrapper q v midpoint bit-identical independently audited native geometry sample");
 ck(mdmp_prepare(a,1./60.,err,sizeof(err))==MDMP_STATE,"double prepare refusal preserves valid pending");
 q2[0]=123;v2[0]=124;m2[0]=125;rev=999;
 ck(mdmp_read_committed(a,q2,MDMP_DOF-1,v2,MDMP_DOF,&rev)==MDMP_INVALID&&q2[0]==123&&v2[0]==124&&rev==999,"bad committed output count remains untouched");
 ck(mdmp_read_committed(a,q2,MDMP_DOF,q2,MDMP_DOF,&rev)==MDMP_INVALID&&q2[0]==123&&rev==999,"alias output refusal");
 ck(mdmp_read_prepared(a,q2,MDMP_DOF,v2,MDMP_DOF,m2,MDMP_DOF-1,&s2)==MDMP_INVALID&&q2[0]==123&&v2[0]==124&&m2[0]==125,"bad prepared output count remains untouched");
 prepared(a,q2,v2,m2,&s2);ck(same(q,q2)&&same(v,v2)&&same(m,m2)&&stat_same(s,s2),"pending state unchanged after rejected calls");
 ck(mdmp_discard(a)==MDMP_OK&&mdmp_discard(a)==MDMP_OK,"idempotent rollback");
 committed(a,input+MDMP_DOF,input+2*MDMP_DOF,0);
 q2[0]=321;ck(mdmp_read_prepared(a,q2,MDMP_DOF,v2,MDMP_DOF,m2,MDMP_DOF,&s2)==MDMP_STATE&&q2[0]==321,"discard invalidates pending without writing");
 ck(mdmp_commit(a)==MDMP_STATE,"discarded commit refused");
 ck(mdmp_prepare(a,1./60.,err,sizeof(err))==MDMP_OK,"reprepare same first step");
 prepared(a,q2,v2,m2,&s2);ck(same(q,q2)&&same(v,v2)&&same(m,m2)&&stat_same(s,s2),"discard and reprepare exact bytes");
 committed(a,input+MDMP_DOF,input+2*MDMP_DOF,0);
 ck(mdmp_prepare(b,1./60.,err,sizeof(err))==MDMP_OK,"fresh sibling first step");
 prepared(b,q2,v2,m2,&s2);ck(same(q,q2)&&same(v,v2)&&same(m,m2)&&stat_same(s,s2),"fresh sibling exact q v midpoint stats");
 ck(mdmp_commit(a)==MDMP_OK,"infallible prepared swap");
 committed(a,q,v,1);committed(b,input+MDMP_DOF,input+2*MDMP_DOF,0);
 ck(mdmp_commit(a)==MDMP_STATE&&mdmp_prepare(a,1./60.,err,sizeof(err))==MDMP_STATE,"one committed step only");
 ck(mdmp_discard(b)==MDMP_OK&&mdmp_discard(a)==MDMP_OK,"discard after sibling and commit");
 committed(a,q,v,1);committed(b,input+MDMP_DOF,input+2*MDMP_DOF,0);
 ck(mdmp_read_prepared(a,q2,MDMP_DOF,v2,MDMP_DOF,m2,MDMP_DOF,&s2)==MDMP_STATE,"commit invalidates scratch visibility");
 memcpy(copy,input,sizeof(input));memcpy(copy+MDMP_DOF,input,MDMP_DOF*sizeof(double));memset(copy+2*MDMP_DOF,0,MDMP_DOF*sizeof(double));
 ck(mdmp_create(copy,MDMP_INPUT_COUNT,bb,MDMP_BOUNDS_COUNT,&static_h,err,sizeof(err))==MDMP_OK,"static create");
 ck(mdmp_prepare(static_h,1./60.,err,sizeof(err))==MDMP_OK,"static prepare");
 prepared(static_h,q2,v2,m2,&s2);ck(s2.iterations==0&&same(q2,input)&&same(m2,input)&&same(v2,copy+2*MDMP_DOF),"static byte-exact q v qmid");
 ck(mdmp_commit(static_h)==MDMP_OK,"static commit");committed(static_h,input,copy+2*MDMP_DOF,1);
 // Finite input with deliberately unphysical velocity: exercises internal
 // numerical refusal and exception containment, not a physical result.
 memcpy(copy,input,sizeof(input));copy[2*MDMP_DOF]=1e307;
 ck(mdmp_create(copy,MDMP_INPUT_COUNT,bb,MDMP_BOUNDS_COUNT,&bad,err,sizeof(err))==MDMP_OK,"finite forced-refusal witness create");
 ck(mdmp_prepare(bad,1./60.,err,sizeof(err))==MDMP_REFUSED&&err[0]!='\0',"solver refusal stays inside wrapper");
 printf("FORCED_REFUSAL %s\n",err);
 committed(bad,copy+MDMP_DOF,copy+2*MDMP_DOF,0);
 ck(mdmp_commit(bad)==MDMP_STATE,"failed prepare cannot commit");
 ck(mdmp_discard(bad)==MDMP_OK,"failed prepare discard");
 mdmp_destroy(a);mdmp_destroy(b);mdmp_destroy(static_h);mdmp_destroy(bad);mdmp_destroy(NULL);
 printf("C_API_FIRSTSTEP checks=%u q_error_m=%.17g v_error_m_s=%.17g midpoint_error_m=%.17g iterations=%u residual_N=%.17g maxlinear_N=%.17g\n",checks,dq,dv,dm,s.iterations,s.residual_N,s.max_linear_residual_N);
 return 0;
}
