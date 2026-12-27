package service

import (
	"crypto/rand"
	"encoding/hex"
	"errors"
	"os"
	"path/filepath"
	"slices"
	"time"
	"warframe-backend/config"
	"warframe-backend/util"
	"warframe-backend/wfdata"
)

var SCREENSHOT_FOLDER_ROOT = filepath.Join(config.DATA_ROOT, "uploads")

func DeleteScreenshot(itemName string, buildId string, screenshotPath string) (*Entry, error) {
	LockInv()
	defer UnlockInv()

	inv := LoadInventory()

	itemEntry, ok := (*inv)[itemName]
	if !ok || itemEntry.Builds == nil {
		return nil, errors.New("build not found")
	}

	var build *Build
	builds := *itemEntry.Builds
	for i := range builds {
		if builds[i].ID == buildId {
			build = &builds[i]
			break
		}
	}
	if build == nil {
		return nil, errors.New("build not found")
	}

	i := slices.Index(build.Screenshots, screenshotPath)
	if i == -1 {
		return nil, errors.New("screenshot not found")
	}

	build.Screenshots = slices.Delete(build.Screenshots, i, i+1)
	(*inv)[itemName] = itemEntry

	err := os.Remove(filepath.Join(SCREENSHOT_FOLDER_ROOT, screenshotPath))
	if err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}

	WriteInv(inv)

	return &itemEntry, nil
}

func AddScreenshot(itemName string, buildId string, data []byte, ext string) (*Entry, error) {
	LockInv()
	defer UnlockInv()

	inv := LoadInventory()

	itemEntry, ok := (*inv)[itemName]
	if !ok || itemEntry.Builds == nil {
		return nil, errors.New("build not found")
	}

	var build *Build
	builds := *itemEntry.Builds
	for i := range builds {
		if builds[i].ID == buildId {
			build = &builds[i]
			break
		}
	}
	if build == nil {
		return nil, errors.New("build not found")
	}

	suffix := make([]byte, 3)
	rand.Read(suffix) // crypto/rand
	fileName := time.Now().Format("20060102-150405") + "-" + hex.EncodeToString(suffix) + ext
	folder := util.Slug(itemName)

	if err := wfdata.AtomicWrite(filepath.Join(SCREENSHOT_FOLDER_ROOT, folder, fileName), data); err != nil {
		return nil, err
	}

	build.Screenshots = append(build.Screenshots, folder+"/"+fileName)
	now := time.Now().Format("2006-01-02T15:04:05")
	itemEntry.Updated = &now
	(*inv)[itemName] = itemEntry

	WriteInv(inv)

	return &itemEntry, nil
}
