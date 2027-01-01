package main

import (
	"log"
	"net/http"

	"warframe-backend/routes"
	"warframe-backend/service"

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

	service.RefreshDataFromApi(false)

	addr := "127.0.0.1:8080"
	log.Printf("Warframe inventory running on http://%s", addr)
	log.Fatal(http.ListenAndServe(addr, r))
}
