package util

import (
	"encoding/json"
	"os"
)

type Dict map[string]any

func LoadJson(path string) Dict {
	jsonFile, _ := os.ReadFile(path)

	var result map[string]any

	_ = json.Unmarshal(jsonFile, &result)

	return result
}

func LoadJsonArray(path string) any {
	jsonFile, _ := os.ReadFile(path)

	var result any

	_ = json.Unmarshal(jsonFile, &result)

	return result
}

func WriteJson(data any, path string) {
	jsonData, _ := json.MarshalIndent(data, "", "	")

	os.WriteFile(path, jsonData, 0644)
}
