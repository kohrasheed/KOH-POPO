package main

import (
	"log"
	"net/http"
)

func main() {
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		log.Printf("Received: %s %s", r.Method, r.URL.String())
		if r.Method == "CONNECT" {
			w.WriteHeader(http.StatusOK)
			return
		}
		w.WriteHeader(http.StatusNotFound)
	})

	log.Printf("Starting minimal proxy on :6969")
	log.Fatal(http.ListenAndServe(":6969", nil))
}
