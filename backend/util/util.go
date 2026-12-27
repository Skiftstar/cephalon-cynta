package util

import (
	"regexp"
	"strings"
)

var nonAlnum = regexp.MustCompile(`[^A-Za-z0-9]+`)

func Slug(key string) string {
	s := strings.ToLower(strings.Trim(nonAlnum.ReplaceAllString(key, "_"), "_"))
	if s == "" {
		return "item"
	}
	return s
}
