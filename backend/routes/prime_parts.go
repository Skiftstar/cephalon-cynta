package routes

import (
	"encoding/json"
	"net/http"
	"warframe-backend/service"
)

type PrimePartsResponse struct {
	OK    bool                   `json:"ok"`
	Entry service.PrimePartsDict `json:"primeParts"`
}

func PatchPrimeParts(writer http.ResponseWriter, req *http.Request) {
	var body service.PrimePartsDict

	err := json.NewDecoder(req.Body).Decode(&body)
	if err != nil {
		http.Error(writer, "Invalid JSON", http.StatusBadRequest)
		return
	}

	newEntry := service.UpdatePrimeParts(body)

	response := PrimePartsResponse{
		true,
		*newEntry,
	}

	json.NewEncoder(writer).Encode(response)
}
