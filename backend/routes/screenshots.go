package routes

import (
	"encoding/json"
	"io"
	"net/http"
	"warframe-backend/config"
	"warframe-backend/service"

	"github.com/go-chi/chi/v5"
)

type ScreenshotResponse struct {
	OK    bool          `json:"ok"`
	Entry service.Entry `json:"entry"`
}

func PostScreenshot(writer http.ResponseWriter, req *http.Request) {

	itemName := chi.URLParam(req, "name")
	buildId := chi.URLParam(req, "id")

	data, err := io.ReadAll(http.MaxBytesReader(writer, req.Body, config.MAX_UPLOAD))
	if err != nil { // also includes if maxupload is exceeded
		http.Error(writer, err.Error(), http.StatusBadRequest)
		return
	}

	ext, ok := config.IMAGE_TYPES[http.DetectContentType(data)]
	if !ok {
		http.Error(writer, "Extension not Supported!", http.StatusBadRequest)
		return
	}

	entry, err := service.AddScreenshot(itemName, buildId, data, ext)

	if err != nil {
		http.Error(writer, err.Error(), http.StatusInternalServerError)
		return
	}

	response := ScreenshotResponse{
		true,
		*entry,
	}

	json.NewEncoder(writer).Encode(response)
}

func DeleteScreenshot(writer http.ResponseWriter, req *http.Request) {

	itemName := chi.URLParam(req, "name")
	buildId := chi.URLParam(req, "id")
	screenshotPath := chi.URLParam(req, "*")

	entry, err := service.DeleteScreenshot(itemName, buildId, screenshotPath)

	if err != nil {
		http.Error(writer, err.Error(), http.StatusInternalServerError)
		return
	}

	response := ScreenshotResponse{
		true,
		*entry,
	}

	json.NewEncoder(writer).Encode(response)
}
