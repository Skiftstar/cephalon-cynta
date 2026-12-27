package routes

import (
	"net/http"
	"path"
	"warframe-backend/service"

	"github.com/go-chi/chi/v5"
)

func GetImage(writer http.ResponseWriter, req *http.Request) {
	service.GetImage(writer, req, service.IMG_DIR, chi.URLParam(req, "file"))
}

func GetUpload(writer http.ResponseWriter, req *http.Request) {
	name := path.Join(chi.URLParam(req, "item"), chi.URLParam(req, "file"))
	service.GetImage(writer, req, service.UPLOADS_DIR, name)
}
