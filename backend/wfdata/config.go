package wfdata

import "time"

const (
	REPO          = "WFCD/warframe-items"
	RAW_BASE      = "https://raw.githubusercontent.com/" + REPO + "/master/data"
	USER_AGENT    = "warframe-inventory-local"
	JSON_TIMEOUT  = 5 * time.Minute // whole request, including the body
	IMAGE_TIMEOUT = time.Minute
	IMAGE_WORKERS = 8
	TIME_LAYOUT   = "2006-01-02T15:04:05"
)
