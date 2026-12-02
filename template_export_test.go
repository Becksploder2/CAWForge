//go:build windows

package main

import (
 "image"
 "image/color"
 "image/png"
 "os"
 "path/filepath"
 "testing"
)

func TestExportTemplateOnlyWithoutPhoto(t *testing.T) {
 dir:=t.TempDir()
 source:=filepath.Join(dir,"F10.png")
 output:=filepath.Join(dir,"export.png")
 src:=image.NewRGBA(image.Rect(0,0,820,820))
 for y:=0;y<820;y++ {for x:=0;x<820;x++ {
  src.SetRGBA(x,y,color.RGBA{uint8(x%256),uint8(y%256),73,255})
 }}
 f,err:=os.Create(source);if err!=nil{t.Fatal(err)}
 if err:=png.Encode(f,src);err!=nil{t.Fatal(err)}
 if err:=f.Close();err!=nil{t.Fatal(err)}
 if err:=exportTemplateOnly(source,output);err!=nil{t.Fatalf("template export failed: %v",err)}
 outFile,err:=os.Open(output);if err!=nil{t.Fatal(err)};defer outFile.Close()
 result,err:=png.Decode(outFile);if err!=nil{t.Fatal(err)}
 if b:=result.Bounds();b.Dx()!=820||b.Dy()!=820{t.Fatalf("wrong size %v",b)}
 for _,p:=range []image.Point{{0,0},{413,250},{819,819}} {
  if src.At(p.X,p.Y)!=result.At(p.X,p.Y){t.Errorf("pixel %v changed during no-photo export",p)}
 }
}

func TestNoPhotoExportRejectsSmallTemplate(t *testing.T){
 dir:=t.TempDir();source:=filepath.Join(dir,"tiny.png")
 f,err:=os.Create(source);if err!=nil{t.Fatal(err)}
 if err:=png.Encode(f,image.NewRGBA(image.Rect(0,0,32,32)));err!=nil{t.Fatal(err)}
 f.Close()
 output:=filepath.Join(dir,"result.png")
 if err:=exportTemplateOnly(source,output);err==nil{t.Fatal("expected small-template error")}
 if _,err:=os.Stat(output);!os.IsNotExist(err){t.Fatal("invalid template created output")}
}

func TestNoPhotoExportDoesNotOverwriteSource(t *testing.T){
 dir:=t.TempDir();source:=filepath.Join(dir,"F3.png")
 f,err:=os.Create(source);if err!=nil{t.Fatal(err)}
 if err:=png.Encode(f,image.NewRGBA(image.Rect(0,0,820,820)));err!=nil{t.Fatal(err)}
 f.Close()
 if err:=exportTemplateOnly(source,source);err==nil{t.Fatal("source overwrite was allowed")}
}


func TestCustomUVTemplateOverridesInstalledSelection(t *testing.T){
 dir:=t.TempDir()
 custom:=filepath.Join(dir,"wwe_uv.png")
 f,err:=os.Create(custom);if err!=nil{t.Fatal(err)}
 if err:=png.Encode(f,image.NewRGBA(image.Rect(0,0,820,820)));err!=nil{t.Fatal(err)}
 f.Close()
 original:=customFaceScanTemplate
 defer func(){customFaceScanTemplate=original}()
 customFaceScanTemplate=custom
 resolved,err:=resolveFaceTextureTemplate("F",10)
 if err!=nil{t.Fatal(err)}
 if resolved!=custom{t.Fatalf("used %s instead of uploaded UV map",resolved)}
}

func TestCustomUVTemplateInvalidDoesNotFallback(t *testing.T){
 dir:=t.TempDir()
 custom:=filepath.Join(dir,"invalid.png")
 if err:=os.WriteFile(custom,[]byte("not an image"),0600);err!=nil{t.Fatal(err)}
 original:=customFaceScanTemplate
 defer func(){customFaceScanTemplate=original}()
 customFaceScanTemplate=custom
 if _,err:=resolveFaceTextureTemplate("F",10);err==nil{t.Fatal("silently fell back to installed generic template")}
}

func TestCustomUVTemplateDimensionsValidated(t *testing.T){
 dir:=t.TempDir()
 p:=filepath.Join(dir,"tiny.png")
 f,err:=os.Create(p);if err!=nil{t.Fatal(err)}
 if err:=png.Encode(f,image.NewRGBA(image.Rect(0,0,90,90)));err!=nil{t.Fatal(err)}
 f.Close()
 if err:=validateCustomScanTemplate(p);err==nil{t.Fatal("accepted an undersized scan template")}
}
