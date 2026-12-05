//go:build windows

package main

import (
 "image/png"
 "os"
 "path/filepath"
 "strings"
 "testing"
)

func TestGraphicGeneratorWritesToUserPicturesAndProducesPNG(t *testing.T) {
 // Real installer directories can be read-only. Exports must be created in
 // the user's profile, independent of the executable's location.
 home:=t.TempDir()
 t.Setenv("USERPROFILE",home)
 t.Setenv("HOME",home)
 out,err:=proceduralGraphic("Attire pattern","burnt orange and white plaid")
 if err!=nil{t.Fatalf("graphic generator failed: %v",err)}
 if !strings.HasPrefix(strings.ToLower(filepath.Clean(out)),strings.ToLower(filepath.Join(home,"Pictures","CAWForge","Graphics"))){
  t.Fatalf("graphic saved outside user profile: %s",out)
 }
 f,err:=os.Open(out);if err!=nil{t.Fatal(err)};defer f.Close()
 image,err:=png.Decode(f);if err!=nil{t.Fatalf("not a PNG: %v",err)}
 if image.Bounds().Dx()!=1024||image.Bounds().Dy()!=1024{t.Fatalf("wrong dimensions: %v",image.Bounds())}
}

func TestGraphicGeneratorDoesNotPretendToSupportOpenEndedPrompts(t *testing.T) {
 _,err:=proceduralGraphic("Wrestler logo","make a photorealistic wolf in a stadium")
 if err==nil||!strings.Contains(err.Error(),"unsupported attire design"){
  t.Fatalf("expected explicit unsupported prompt error; got %v",err)
 }
}
