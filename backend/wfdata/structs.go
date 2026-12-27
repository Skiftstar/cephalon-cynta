package wfdata

import "sync"

// Drop is one place an item or part can be obtained.
type Drop struct {
	Location     string   `json:"location"`
	Chance       *float64 `json:"chance"`
	Rarity       *string  `json:"rarity"`
	RelicVaulted *bool    `json:"relicVaulted,omitempty"` // nil: not a (known) relic
}

// Component is one ingredient of an item's recipe.
type Component struct {
	ID       string  `json:"id"`
	Name     string  `json:"name"`
	Kind     string  `json:"kind"`    // "part", "item" or "resource"
	ItemKey  *string `json:"itemKey"` // set only when Kind is "item"
	Count    int     `json:"count"`
	Ducats   *int    `json:"ducats"`
	Tradable *bool   `json:"tradable"`
	Drops    []Drop  `json:"drops"`
}

// Item is one slimmed record in items.json.
type Item struct {
	Key         string      `json:"key"`
	Name        string      `json:"name"`
	Category    *string     `json:"category"`
	Type        *string     `json:"type"`
	Image       *string     `json:"image"`
	MR          int         `json:"mr"`
	Prime       bool        `json:"prime"`
	Vaulted     bool        `json:"vaulted"`
	Wiki        *string     `json:"wiki"`
	Description *string     `json:"description"`
	BuildPrice  *int        `json:"buildPrice"`
	BuildTime   *int        `json:"buildTime"`
	MarketCost  *int        `json:"marketCost"`
	BpCost      *int        `json:"bpCost"`
	Released    *string     `json:"released"`
	Tradable    *bool       `json:"tradable"`
	Drops       []Drop      `json:"drops"`
	Components  []Component `json:"components"`
}

// Meta is the content of meta.json.
type Meta struct {
	FetchedAt   string  `json:"fetched_at"`
	Source      string  `json:"source"`
	Commit      *string `json:"commit"`
	Items       int     `json:"items"`
	Relics      int     `json:"relics"`
	ImageErrors int     `json:"image_errors"`
}

// ------------------------------------------------------------------ raw types

type rawDrop struct {
	Location string   `json:"location"`
	Chance   *float64 `json:"chance"`
	Rarity   *string  `json:"rarity"`
}

type rawComponent struct {
	rawItem
	ItemCount *int `json:"itemCount"`
}

type rawItem struct {
	UniqueName  string         `json:"uniqueName"`
	Name        string         `json:"name"`
	Category    *string        `json:"category"`
	Type        *string        `json:"type"`
	ImageName   *string        `json:"imageName"`
	MasteryReq  int            `json:"masteryReq"`
	Masterable  bool           `json:"masterable"`
	IsPrime     bool           `json:"isPrime"`
	Vaulted     *bool          `json:"vaulted"`
	WikiaURL    *string        `json:"wikiaUrl"`
	Description *string        `json:"description"`
	BuildPrice  *int           `json:"buildPrice"`
	BuildTime   *int           `json:"buildTime"`
	MarketCost  *int           `json:"marketCost"`
	BpCost      *int           `json:"bpCost"`
	ReleaseDate *string        `json:"releaseDate"`
	Tradable    *bool          `json:"tradable"`
	Ducats      *int           `json:"ducats"`
	Drops       []rawDrop      `json:"drops"`
	Components  []rawComponent `json:"components"`
}

func (r *rawItem) isCategory(name string) bool { return r.Category != nil && *r.Category == name }

// ------------------------------------------------------------------- progress

// State is a snapshot of a refresh
type State struct {
	Running    bool     `json:"running"`
	Step       string   `json:"step"`
	Done       int      `json:"done"`
	Total      int      `json:"total"`
	Errors     []string `json:"errors"`
	FinishedAt *string  `json:"finished_at"`
	Message    string   `json:"message"`
}

// Progress is thread-safe refresh progress, polled by the web UI.
type Progress struct {
	mu    sync.Mutex
	state State
}
