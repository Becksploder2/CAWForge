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

func TestGrayMorphAndSkinFaceLibrariesRemainSeparate(t *testing.T){
 root:=t.TempDir()
 oldSkin,oldMorph,oldGender,oldSlot,oldFace,oldCustom:=templateLibraryDir,morphTemplateLibraryDir,gender,template,faceTemplateNumber,customFaceScanTemplate
 defer func(){templateLibraryDir=oldSkin;morphTemplateLibraryDir=oldMorph;gender=oldGender;template=oldSlot;faceTemplateNumber=oldFace;customFaceScanTemplate=oldCustom}()
 templateLibraryDir=filepath.Join(root,"assets","templates")
 morphTemplateLibraryDir=filepath.Join(root,"assets","morph-templates")
 gender="F";template=17;faceTemplateNumber=2;customFaceScanTemplate=""
 morph:=filepath.Join(morphTemplateLibraryDir,"Female","F17.png")
 skin:=filepath.Join(templateLibraryDir,"Female","F2.png")
 for _,name:=range []string{morph,skin}{
  if err:=os.MkdirAll(filepath.Dir(name),0755);err!=nil{t.Fatal(err)}
  f,err:=os.Create(name);if err!=nil{t.Fatal(err)}
  if err:=png.Encode(f,image.NewRGBA(image.Rect(0,0,820,820)));err!=nil{t.Fatal(err)}
  if err:=f.Close();err!=nil{t.Fatal(err)}
 }
 if result:=findTemplatePreview();result!=morph{t.Fatalf("morph preview picked %q instead of %q",result,morph)}
 target,err:=resolveFaceTextureTemplate(gender,faceTemplateNumber)
 if err!=nil{t.Fatal(err)}
 if target!=skin{t.Fatalf("face texture picked %q instead of %q",target,skin)}
 if _,err:=resolveFaceTextureTemplate(gender,17);err==nil{t.Fatal("gray morph slot was incorrectly accepted as a face UV template")}
}

func TestGrayMorphIndexUsesSeparateDirectoryAndTwentySlots(t *testing.T){
 root:=t.TempDir()
 oldSkin,oldMorph:=templateLibraryDir,morphTemplateLibraryDir
 defer func(){templateLibraryDir=oldSkin;morphTemplateLibraryDir=oldMorph}()
 templateLibraryDir=filepath.Join(root,"assets","templates")
 morphTemplateLibraryDir=filepath.Join(root,"assets","morph-templates")
 gray:=filepath.Join(morphTemplateLibraryDir,"Male","M20.png")
 if err:=os.MkdirAll(filepath.Dir(gray),0755);err!=nil{t.Fatal(err)}
 f,err:=os.Create(gray);if err!=nil{t.Fatal(err)}
 imageData:=image.NewRGBA(image.Rect(0,0,96,96))
 for y:=0;y<96;y++{for x:=0;x<96;x++{imageData.SetRGBA(x,y,color.RGBA{uint8(x*2),uint8(y*2),100,255})}}
 if err:=png.Encode(f,imageData);err!=nil{t.Fatal(err)}
 if err:=f.Close();err!=nil{t.Fatal(err)}
 next,_:=scanIndex()
 if len(next.Entries)!=1||next.Entries[0].ID!="M20"{t.Fatalf("expected M20 gray morph index, got %+v",next.Entries)}
 if _,err:=os.Stat(filepath.Join(templateLibraryDir,"calibration_index.json"));!os.IsNotExist(err){t.Fatalf("morph index polluted face texture directory: %v",err)}
}
