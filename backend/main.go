package main

import (
	"log"
	"net/http"
	"strings"

	"warframe-backend/config"

	"warframe-backend/routes"

	"github.com/go-chi/chi/v5"
	"github.com/go-chi/chi/v5/middleware"
)

func main() {
	r := chi.NewRouter()
	r.Use(middleware.Logger)

	r.Patch("/api/prime-parts", routes.PatchPrimeParts)
	r.Patch("/api/inventory/{name}", routes.PatchItemEntry)

	r.Post("/api/refresh", routes.PostWfDataRefresh)
	r.Post("/api/inventory/{name}/builds/{id}/screenshots", routes.PostScreenshot)

	r.Delete("/api/inventory/{name}/builds/{id}/screenshots/*", routes.DeleteScreenshot)

	r.Get("/api/items", routes.GetItems)
	r.Get("/img/{file}", routes.GetImage)
	r.Get("/uploads/{item}/{file}", routes.GetUpload)
	r.Get("/api/refresh", routes.GetWfDataRefresh)

	// the webpage
	r.Handle("/*", webFiles())

	addr := "127.0.0.1:8080"
	log.Printf("Warframe inventory running on http://%s", addr)
	log.Fatal(http.ListenAndServe(addr, r))
}

// handle files from /web
func webFiles() http.Handler {
	files := http.FileServer(http.Dir(config.WEB_ROOT))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		p := r.URL.Path
		if p == "/" || strings.HasSuffix(p, ".html") || strings.HasSuffix(p, ".js") || strings.HasSuffix(p, ".css") {
			w.Header().Set("Cache-Control", "no-cache")
		}
		files.ServeHTTP(w, r)
	})
}
