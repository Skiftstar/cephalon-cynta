package routes

import (
	"encoding/json"
	"net/http"
	"warframe-backend/service"

	"github.com/go-chi/chi/v5"
)

func PatchItemEntry(writer http.ResponseWriter, req *http.Request) {
	name := chi.URLParam(req, "name")
	var body service.Entry

	err := json.NewDecoder(req.Body).Decode(&body)
	if err != nil {
		http.Error(writer, "Invalid JSON", http.StatusBadRequest)
		return
	}

	updatedEntry := service.UpdateInventoryEntry(name, body)

	response := map[string]any{
		"ok":    true,
		"entry": updatedEntry,
	}

	json.NewEncoder(writer).Encode(response)
}
