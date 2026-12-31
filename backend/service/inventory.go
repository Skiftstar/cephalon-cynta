package service

import (
	"encoding/json"
	"errors"
	"path/filepath"
	"sync"
	"time"
	"warframe-backend/config"
	"warframe-backend/util"
)

type Inventory map[string]Entry

type Status string

const (
	StatusDone       Status = "done"
	StatusUnfinished Status = "unfinished"
	StatusNotOwned   Status = "not_owned"
	StatusUnknown    Status = "unknown"
)

// all optional cuz of the patch method
type Entry struct {
	Status   *Status         `json:"status"`
	Notes    *string         `json:"notes"`
	Wishlist *bool           `json:"wishlist"`
	Priority *int            `json:"priority"` // 0-3
	Planned  *bool           `json:"planned,omitempty"`
	Parts    *map[string]any `json:"parts"` // either number owned or boolean
	Builds   *[]Build        `json:"builds"`
	Updated  *string         `json:"updated"`
}

type Build struct {
	ID          string      `json:"id"`
	Name        string      `json:"name"`
	Notes       string      `json:"notes"`
	Tags        BuildTags   `json:"tags"`
	Links       []Link      `json:"links"`
	Screenshots []string    `json:"screenshots"` // paths relative to data/uploads/
	Linked      []BuildLink `json:"linked"`
}

type BuildTags struct {
	SP       bool `json:"sp"`
	Icebind  bool `json:"icebind"`
	LevelCap bool `json:"levelcap"`
}

type Link struct {
	URL   string `json:"url"`
	Label string `json:"label"`
}

// BuildLink points to a build of another item.
type BuildLink struct {
	Key   string `json:"key"`   // item key
	Build string `json:"build"` // build ID
}

var INVENTORY_PATH = filepath.Join(config.DATA_ROOT, "inventory.json")

var inventoryMu sync.Mutex

func LoadInventory() *Inventory {
	data := util.LoadJson(INVENTORY_PATH)

	jsonData, _ := json.Marshal(data)

	var inventory Inventory

	_ = json.Unmarshal(jsonData, &inventory)

	return &inventory
}

func UpdateInventoryEntry(itemName string, body Entry) (*Entry, error) {
	LockInv()
	defer UnlockInv()

	inv := LoadInventory()

	itemEntry, exists := (*inv)[itemName]

	if (!exists) {
		return nil, errors.New("Item " + itemName + " not found")
	}

	setIf(&itemEntry.Status, body.Status)
	setIf(&itemEntry.Notes, body.Notes)
	setIf(&itemEntry.Wishlist, body.Wishlist)
	setIf(&itemEntry.Priority, body.Priority)
	setIf(&itemEntry.Planned, body.Planned)
	setIf(&itemEntry.Parts, body.Parts)
	setIf(&itemEntry.Builds, body.Builds)
	now := time.Now().Format("2006-01-02T15:04:05")
	itemEntry.Updated = &now

	(*inv)[itemName] = itemEntry
	WriteInv(inv)

	return &itemEntry, nil
}

func WriteInv(inventory *Inventory) {
	util.WriteJson(&inventory, INVENTORY_PATH)
}

func setIf[T any](dst **T, src *T) {
	if src != nil {
		*dst = src
	}
}

func LockInv() {
	inventoryMu.Lock()
}

func UnlockInv() {
	inventoryMu.Unlock()
}
