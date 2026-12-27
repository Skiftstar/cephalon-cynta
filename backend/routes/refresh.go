package routes

import (
	"encoding/json"
	"net/http"
	"warframe-backend/service"
	"warframe-backend/wfdata"
)

type PostRefreshResponse struct {
	OK      bool `json:"ok"`
	Started bool `json:"started"`
	wfdata.State
}

func PostWfDataRefresh(writer http.ResponseWriter, req *http.Request) {
	var body service.RefreshRequestBody

	var forceImages bool = false

	if body.ForceImages != nil {
		forceImages = *body.ForceImages
	}

	started := service.RefreshDataFromApi(forceImages)

	response := PostRefreshResponse{
		true,
		started,
		service.GetWfDataProgress().Snapshot(),
	}

	json.NewEncoder(writer).Encode(response)
}

func GetWfDataRefresh(writer http.ResponseWriter, req *http.Request) {
	response := service.GetWfDataProgress().Snapshot()
	json.NewEncoder(writer).Encode(response)
}
