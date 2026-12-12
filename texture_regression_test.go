package main

import (
 "image"
 "image/color"
 "image/png"
 "os"
 "path/filepath"
 "testing"
)

// Synthetic fixtures avoid distributing real-person photographs.
func TestTextureExportDimensions(t *testing.T) {
 for _, size := range []image.Point{{100,100},{300,600},{600,300}} {
  t.Run(size.String(),func(t *testing.T){
   dir:=t.TempDir()
   src:=filepath.Join(dir,"input.png")
   dst:=filepath.Join(dir,"output.png")
   im:=image.NewRGBA(image.Rect(0,0,size.X,size.Y))
   for y:=0;y<size.Y;y++ { for x:=0;x<size.X;x++ {
    im.SetRGBA(x,y,color.RGBA{180,130,100,255})
   }}
   f,err:=os.Create(src);if err!=nil{t.Fatal(err)}
   err=png.Encode(f,im);closeErr:=f.Close()
   if err!=nil{t.Fatal(err)};if closeErr!=nil{t.Fatal(closeErr)}
   if err:=generateTexture(src,dst);err!=nil{t.Fatal(err)}
   out,err:=os.Open(dst);if err!=nil{t.Fatal(err)};defer out.Close()
   decoded,err:=png.Decode(out);if err!=nil{t.Fatal(err)}
   if decoded.Bounds().Size()!=(image.Point{820,820}){t.Fatalf("unexpected bounds: %v",decoded.Bounds())}
   for _,p:=range []image.Point{{0,0},{410,410},{819,819}}{
    r,g,b,a:=decoded.At(p.X,p.Y).RGBA()
    if a!=65535 || r>>8<179 || r>>8>180 || g>>8<129 || g>>8>130 || b>>8<99 || b>>8>100 {t.Fatalf("unexpected flat skin pixel at %v: %v",p,decoded.At(p.X,p.Y))}
   }
  })
 }
}

func TestTextureRejectsMissingInput(t *testing.T){
 dir:=t.TempDir()
 dst:=filepath.Join(dir,"output.png")
 if err:=generateTexture(filepath.Join(dir,"missing.png"),dst);err==nil{t.Fatal("expected missing input error")}
 if _,err:=os.Stat(dst);!os.IsNotExist(err){t.Fatalf("unexpected output state: %v",err)}
}
