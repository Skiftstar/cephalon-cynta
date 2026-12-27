package config

// TIL this is a shorthand version to write 20 Megabytes lol
const MAX_UPLOAD = 20 << 20

const DATA_ROOT = "../data"
const WEB_ROOT = "../web"

var IMAGE_TYPES = map[string]string{
	"image/png":  ".png",
	"image/jpeg": ".jpg",
	"image/webp": ".webp",
	"image/gif":  ".gif",
}
