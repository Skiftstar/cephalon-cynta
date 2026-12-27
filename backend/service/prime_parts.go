package service

import (
	"encoding/json"
	"strings"
	"time"
	"warframe-backend/util"
)

type PrimePartsDict struct {
	ScannedAt string             `json:"scanned_at"`
	Parts     map[string]float64 `json:"parts"`
	Tiles     map[string]float64 `json:"tiles"`
	Unmatched []string           `json:"unmatched"`
	EditedAt  string             `json:"edited_at"`
}

const PRIME_PARTS_PATH = "../output/prime_parts.json"

func LoadPrimeParts() *PrimePartsDict {
	data := util.LoadJson(PRIME_PARTS_PATH)

	jsonData, _ := json.Marshal(data)

	var parts PrimePartsDict

	_ = json.Unmarshal(jsonData, &parts)

	return &parts
}

func UpdatePrimeParts(body PrimePartsDict) *PrimePartsDict {
	changes := body.Parts
	json := LoadPrimeParts()

	current_parts := json.Parts

	for name, count := range changes {
		if count < 0 || count > 9999 {
			panic("Nopeee")
		}
		name = strings.ToUpper(name)
		if count == 0 {
			delete(current_parts, name)
		} else {
			current_parts[name] = count
		}
	}
	json.EditedAt = time.Now().Format("2006-01-02T15:04:05")
	util.WriteJson(json, PRIME_PARTS_PATH)

	return json
}
