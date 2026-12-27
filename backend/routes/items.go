package routes

import (
	"encoding/json"
	"net/http"
	"warframe-backend/service"
)

func GetItems(writer http.ResponseWriter, req *http.Request) {
	response := map[string]any{
		"items":      service.LoadWfItemDataFromFile(),
		"inventory":  service.LoadInventory(),
		"meta":       service.LoadWfDataMetadata(),
		"primeParts": service.LoadPrimeParts(),
		"refresh":    service.GetWfDataProgress().Snapshot(),
	}

	json.NewEncoder(writer).Encode(response)
}
