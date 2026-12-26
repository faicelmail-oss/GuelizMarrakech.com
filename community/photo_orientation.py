"""Conservative image-content orientation hints. No images leave the server.
The model is downloaded once from its published, pinned Apache-2.0 release.
Only a display angle is returned; the original photo remains unchanged.
"""
import hashlib,io,json,os,sys,subprocess,tempfile,urllib.request,fcntl
from pathlib import Path
from PIL import Image,ImageOps

MODEL_VERSION='tinylens-small-int8-dfe36fa8-strict2'
MODEL_URL='https://huggingface.co/tinylens/image-orientation-small/resolve/dfe36fa8bc66cd6242cde1fc85baba2053c60763/onnx/model_quantized.onnx'
MODEL_SHA='df53b42101d5b9eaf9acbfb88b82aed9ea491118c2f81b981571f971ceb0ee3c'
MODEL_BYTES=22143909
# Operator-confirmed display orientation for an ambiguous overhead image.
# The unique public photo ID is immutable. Bind the correction to the original
# image's SHA-256, never change the stored image or infer provenance.
CONFIRMED={
 'PLFgAKDpUfZ0vZnTqPJRw9Tb':{'place':'le-68-bar-a-vin','sha256':'849468d811db6760edd99f2629aabd2c844bf9b0fa129c3412e0184f4d1f496d','angle':270}
}
def confirmed_angle(pid,place,body=None):
    item=CONFIRMED.get(pid)
    if not item or item['place']!=place:return None
    if body is not None and hashlib.sha256(body).hexdigest()!=item['sha256']:return None
    return item['angle']

SCHEMA="""CREATE TABLE IF NOT EXISTS photo_orientation_hints (
 photo_id text PRIMARY KEY REFERENCES photos(id) ON DELETE CASCADE,
 model text NOT NULL,
 angle smallint NOT NULL CHECK(angle IN (0,90,180,270)),
 confident boolean NOT NULL
);"""
def safe_model():
    root=Path(tempfile.gettempdir())/'gueliz-orientation'
    root.mkdir(mode=0o700,exist_ok=True)
    file=root/'model.onnx'
    if file.exists() and file.stat().st_size==MODEL_BYTES and hashlib.sha256(file.read_bytes()).hexdigest()==MODEL_SHA:return file
    with urllib.request.urlopen(urllib.request.Request(MODEL_URL,headers={'User-Agent':'GuelizMarrakech/1.0'}),timeout=12) as res:
        data=res.read(MODEL_BYTES+1)
    if len(data)!=MODEL_BYTES or hashlib.sha256(data).hexdigest()!=MODEL_SHA:raise ValueError('model_integrity')
    tmp=root/('model-'+str(os.getpid())+'.tmp');tmp.write_bytes(data);os.replace(tmp,file)
    return file

def decide(predict,image):
    # Model classes mean clockwise rotation *present* in the image.
    # Require enough evidence in both the original and the proposed correction.
    import math
    raw=[float(v) for v in predict(image)]
    if not all(math.isfinite(x) and 0<=x<=1 for x in raw) or len(raw)!=4:return {'angle':0,'confident':False}
    order=sorted(range(4),key=raw.__getitem__,reverse=True)
    k=order[0]
    if raw[k]<.84 or raw[k]-raw[order[1]]<.65:return {'angle':0,'confident':False}
    if k==0:return {'angle':0,'confident':True}
    check=[float(v) for v in predict(image.rotate(k*90,expand=True))]
    if len(check)!=4 or not all(math.isfinite(x) and 0<=x<=1 for x in check) or check[0]<.90 or check[0]-max(check[1:])<.65:return {'angle':0,'confident':False}
    return {'angle':(-k*90)%360,'confident':True}

def infer(body,model_path=None):
    import numpy as np
    import onnxruntime as ort
    model_path=model_path or safe_model()
    opt=ort.SessionOptions();opt.intra_op_num_threads=1;opt.inter_op_num_threads=1
    opt.enable_cpu_mem_arena=False;opt.enable_mem_pattern=False;opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
    session=ort.InferenceSession(str(model_path),sess_options=opt,providers=['CPUExecutionProvider'])
    with Image.open(io.BytesIO(body)) as im:
        if im.width*im.height>24_000_000:raise ValueError('image_pixels')
        im=ImageOps.exif_transpose(im).convert('RGB')
    def predict(image):
        image=image.copy();scale=224/max(image.size)
        image=image.resize((max(1,round(image.width*scale)),max(1,round(image.height*scale))),Image.Resampling.BICUBIC)
        frame=Image.new('RGB',(224,224),(128,128,128));frame.paste(image,((224-image.width)//2,(224-image.height)//2))
        x=(np.asarray(frame,np.float32)/255).transpose(2,0,1)[None]
        return session.run(None,{'pixel_values':x})[0][0]
    return decide(predict,im)

def isolated_hint(body):
    """Bound CPU/memory across gunicorn workers; never delay ordinary photo serving."""
    lock=Path(tempfile.gettempdir())/'gueliz-orientation.lock'
    with lock.open('a+b') as handle:
        try:fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return None
        try:
            env={k:os.environ[k] for k in ('PATH','HOME','TMPDIR','LANG','LC_ALL','LD_LIBRARY_PATH','HTTP_PROXY','HTTPS_PROXY','NO_PROXY','SSL_CERT_FILE','SSL_CERT_DIR','PYTHONPATH') if k in os.environ};env.update(OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
            result=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--infer'],input=body,capture_output=True,timeout=22,env=env,check=True)
            data=json.loads(result.stdout)
            if data.get('angle') not in (0,90,180,270) or not isinstance(data.get('confident'),bool):return None
            return data
        except (OSError,ValueError,subprocess.SubprocessError):return None
        finally:fcntl.flock(handle,fcntl.LOCK_UN)

if __name__=='__main__' and sys.argv[1:]==['--infer']:
    body=sys.stdin.buffer.read(800001)
    if len(body)>800000:raise SystemExit(1)
    print(json.dumps(infer(body)))
