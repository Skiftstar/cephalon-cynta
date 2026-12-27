package service

import (
	"net/http"
	"os"
	"path/filepath"
	"warframe-backend/config"
)

var IMG_DIR = filepath.Join(config.DATA_ROOT, "img")
var UPLOADS_DIR = filepath.Join(config.DATA_ROOT, "uploads")

// Name comes from url, root.Open refuses absolute paths and .., etc. so escaping isnt possible
func GetImage(writer http.ResponseWriter, req *http.Request, dir, name string) {
	root, err := os.OpenRoot(dir)
	if err != nil {
		http.Error(writer, "folder missing: "+dir, http.StatusInternalServerError)
		return
	}
	defer root.Close()

	f, err := root.Open(name)
	if err != nil {
		http.NotFound(writer, req)
		return
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || info.IsDir() {
		http.NotFound(writer, req)
		return
	}
	writer.Header().Set("Cache-Control", "max-age=86400")
	http.ServeContent(writer, req, info.Name(), info.ModTime(), f)
}
