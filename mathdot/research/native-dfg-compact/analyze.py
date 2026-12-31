from pathlib import Path
import struct,math,hashlib,statistics,json,sys
p=Path(sys.argv[1]);truth=struct.unpack('<33024d',(p/'truth64.bin').read_bytes());f32=struct.unpack('<33024f',(p/'dfg-output-f32.bin').read_bytes());gpu=struct.unpack('<33024e',(p/'dfg-output-rg16f.bin').read_bytes());hostb=struct.pack('<33024e',*f32);host=struct.unpack('<33024e',hostb);ref=struct.unpack('<33024e',struct.pack('<33024e',*truth))
def metric(a,b):
    e=[abs(x-y) for x,y in zip(a,b)];i=max(range(len(e)),key=e.__getitem__);return {'max':e[i],'mae':statistics.mean(e),'rms':math.sqrt(sum(x*x for x in e)/len(e)),'worst':{'x':(i//2)%128,'y':(i//2)//128,'channel':i%2,'actual':a[i],'expected':b[i]}}
def comp(a,b):
    return {'channels_equal':sum(x==y for x,y in zip(a,b)),'texels_equal':sum(a[i]==b[i] and a[i+1]==b[i+1] for i in range(0,len(a),2)),'greater':sum(x>y for x,y in zip(a,b)),'less':sum(x<y for x,y in zip(a,b))}
out={'f32_vs_truth':metric(f32,truth),'gpu_half_vs_truth':metric(gpu,truth),'host_half_vs_truth':metric(host,truth),'ideal_half_vs_truth':metric(ref,truth),'gpu_vs_ideal_half':comp(gpu,ref),'host_vs_ideal_half':comp(host,ref),'gpu_vs_host_half':comp(gpu,host),'gpu_vs_f32':{'greater':sum(x>y for x,y in zip(gpu,f32)),'less':sum(x<y for x,y in zip(gpu,f32)),'equal':sum(x==y for x,y in zip(gpu,f32))},'reference_sha':hashlib.sha256((p/'truth64.bin').read_bytes()).hexdigest(),'f32_sha':hashlib.sha256((p/'dfg-output-f32.bin').read_bytes()).hexdigest(),'gpu_half_sha':hashlib.sha256((p/'dfg-output-rg16f.bin').read_bytes()).hexdigest(),'host_half_sha':hashlib.sha256(hostb).hexdigest()}
(p/'dfg-output-rne-rg16f.bin').write_bytes(hostb)
print(json.dumps(out))
