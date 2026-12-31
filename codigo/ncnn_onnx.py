"""Converte os modelos do Real-ESRGAN do formato ncnn (.param + .bin) para ONNX. Usado por realcar_sprites.py."""
import os
import numpy as np, onnx
from onnx import helper as h, numpy_helper as nh, TensorProto as T


def converte(pasta, name, saida):
    L=open(os.path.join(pasta,name+'.param')).read().split('\n')[2:];b=open(os.path.join(pasta,name+'.bin'),'rb').read();o=0;N=[];I=[]
    for l in L:
        t=l.split()
        if not t:continue
        ty,nm,ni,no=t[0],t[1],int(t[2]),int(t[3]);inp=t[4:4+ni];out=t[4+ni:4+ni+no];p=dict(x.split('=') for x in t[4+ni+no:])
        if ty=='Input':continue
        if ty=='Split':N+=[h.make_node('Identity',inp,[q]) for q in out]
        elif ty=='Convolution':
            c=int(p['0']);n=int(p['6']);k=int(p['1']);tag=int.from_bytes(b[o:o+4],'little');o+=4
            if tag==0x01306B47:w=np.frombuffer(b,np.float16,n,o).astype(np.float32);o+=(n*2+3)//4*4
            elif tag==0:w=np.frombuffer(b,np.float32,n,o);o+=n*4
            else:raise Exception(hex(tag))
            bi=np.frombuffer(b,np.float32,c,o);o+=c*4
            I+=[nh.from_array(w.reshape(c,-1,k,k),nm+'w'),nh.from_array(bi,nm+'b')];act=p.get('9')=='2'
            N.append(h.make_node('Conv',inp+[nm+'w',nm+'b'],[nm+'_c' if act else out[0]],kernel_shape=[k,k],pads=[k//2]*4))
            if act:N.append(h.make_node('LeakyRelu',[nm+'_c'],out,alpha=float(p['-23310'].split(',')[1])))
        elif ty=='Concat':N.append(h.make_node('Concat',inp,out,axis=1))
        elif ty=='BinaryOp':assert p.get('0','0')=='0';N.append(h.make_node('Add',inp,out))
        elif ty=='Eltwise':
            assert p['0']=='1';c=[float(x) for x in p['-23301'].split(',')[1:]];ns=[]
            for i,(x,k) in enumerate(zip(inp,c)):
                if k==1:ns.append(x);continue
                I.append(nh.from_array(np.float32(k),nm+f'k{i}'));N.append(h.make_node('Mul',[x,nm+f'k{i}'],[nm+f'm{i}']));ns.append(nm+f'm{i}')
            N.append(h.make_node('Add',ns,out))
        elif ty=='Interp':
            assert p['0']=='1';I.append(nh.from_array(np.array([1,1,2,2],np.float32),nm+'s'));N.append(h.make_node('Resize',[inp[0],'',nm+'s'],out,mode='nearest',coordinate_transformation_mode='asymmetric',nearest_mode='floor'))
        else:raise Exception(ty)
    assert o==len(b),(o,len(b))
    g=h.make_graph(N,'g',[h.make_tensor_value_info('data',T.FLOAT,[1,3,None,None])],[h.make_tensor_value_info('output',T.FLOAT,[1,3,None,None])],I)
    m=h.make_model(g,opset_imports=[h.make_opsetid('',13)]);m.ir_version=8;onnx.save(m,saida)
