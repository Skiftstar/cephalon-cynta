package service

import (
	"context"
	"path/filepath"
	"warframe-backend/config"
	"warframe-backend/util"
	"warframe-backend/wfdata"
)

// can also be omitted
type RefreshRequestBody struct {
	ForceImages *bool `json:"forceImages"`
}

// Item Data from WF-Items https://github.com/wfcd/warframe-items
const WF_ITEMS_DATA_PATH_ROOT = ".."

var WF_ITEMS_DATA_PATH_FILE = filepath.Join(config.DATA_ROOT, "items.json")

var (
	wf       = wfdata.New(WF_ITEMS_DATA_PATH_ROOT)
	progress = wfdata.NewProgress()
)

func LoadWfItemDataFromFile() any {
	data := util.LoadJsonArray(WF_ITEMS_DATA_PATH_FILE)
	return data
}

func GetWfDataProgress() *wfdata.Progress {
	return progress
}

func RefreshDataFromApi(forceImages bool) bool {
	return wf.Start(context.Background(), progress, forceImages)
}
