package routes

import (
	"encoding/json"
	"net/http"
	"strings"
	"warframe-backend/service"

	"github.com/go-chi/chi/v5"
)

func PatchItemEntry(writer http.ResponseWriter, req *http.Request) {
	name := strings.ToUpper(chi.URLParam(req, "name"))
	var body service.Entry

	err := json.NewDecoder(req.Body).Decode(&body)
	if err != nil {
		http.Error(writer, "Invalid JSON", http.StatusBadRequest)
		return
	}

	updatedEntry, err := service.UpdateInventoryEntry(name, body)

	if (err != nil) {
		http.Error(writer, err.Error(), http.StatusBadRequest)
		return
	}

	response := map[string]any{
		"ok":    true,
		"entry": updatedEntry,
	}

	json.NewEncoder(writer).Encode(response)
}
