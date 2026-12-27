package service

import (
	"encoding/json"
	"path/filepath"
	"warframe-backend/config"
	"warframe-backend/util"
)

// Metadata for data pulled from https://github.com/wfcd/warframe-items
type WfDataMetadataDict struct {
	FetchedAt   string `json:"fetched_at"`
	Source      string `json:"source"`
	Commit      string `json:"commit"`
	Items       int    `json:"items"`
	Relics      int    `json:"relics"`
	ImageErrors int    `json:"image_errors"`
}

var WF_DATA_METADATA_PATH = filepath.Join(config.DATA_ROOT, "meta.json")

func LoadWfDataMetadata() *WfDataMetadataDict {
	data := util.LoadJson(WF_DATA_METADATA_PATH)

	jsonData, _ := json.Marshal(data)

	var parts WfDataMetadataDict

	_ = json.Unmarshal(jsonData, &parts)

	return &parts
}
