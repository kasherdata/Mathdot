from study import *
def visual():
    n=33; t=q(np.linspace(0,1,n),'u8'); x=np.linspace(0,1,512)
    raw=sample_1d(x,t,'raw');fix=sample_1d(x,t,'fixed')
    # Three rows are accurately displayed U8 ramp, then zoomed near ends.
    W=512; H=215; im=Image.new('RGB',(W,H),(25,30,35));dr=ImageDraw.Draw(im)
    for j,(a,name) in enumerate([(x,'Reference'),(raw,'Raw 33 LUT'),(fix,'Endpoint-correct')]):
      arr=np.tile(nearest_code(a).astype(np.uint8),(18,1))
      im.paste(Image.fromarray(arr).convert('RGB'),(0,j*32+12));dr.text((3,j*32),name,fill=(235,235,235))
    # Plot coordinate mapping error +- 5 codes on plain dark chart.
    y0=155;dr.line((0,y0,W,y0),fill=(150,150,150))
    for k in range(1,5):
      dr.line((0,y0+k*9,W,y0+k*9),fill=(60,65,70));dr.line((0,y0-k*9,W,y0-k*9),fill=(60,65,70))
    for a,col in [(raw,(255,114,101)),(fix,(112,220,162))]:
      pts=[(i,int(y0-(a[i]-x[i])*255*9)) for i in range(W)];dr.line(pts,fill=col,width=2)
    dr.text((4,198),'Error ×255 codes: red raw, green corrected; horizontal line=0.',fill=(230,230,230))
    buf=io.BytesIO();im.save(buf,format='PNG');print(base64.b64encode(buf.getvalue()).decode())
visual()
