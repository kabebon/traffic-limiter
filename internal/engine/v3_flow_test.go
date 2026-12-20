package engine

import (
	"context"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"sync"
	"testing"
	"time"

	"github.com/traffic-limiter/internal/config"
	"github.com/traffic-limiter/internal/remnawave"
	"github.com/traffic-limiter/internal/state"
	"github.com/traffic-limiter/internal/webhook"
)

func TestV3WhitelistFlow(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	const basic = "11111111-0000-0000-0000-000000000001"
	const wl = "22222222-0000-0000-0000-000000000002"
	var mu sync.Mutex
	panel := struct {
		ID       int64    `json:"id"`
		Status   string   `json:"status"`
		Limit    int64    `json:"trafficLimitBytes"`
		Strategy string   `json:"trafficLimitStrategy"`
		Squads   []string `json:"activeInternalSquads"`
	}{42, "LIMITED", 100, "NO_RESET", []string{basic, wl}}
	writes := 0
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		switch {
		case r.Method == "GET" && r.URL.Path == "/api/users/42":
		case r.Method == "PATCH" && r.URL.Path == "/api/users":
			var req map[string]json.RawMessage
			if err := json.NewDecoder(r.Body).Decode(&req); err != nil || string(req["id"]) != "42" || req["uuid"] != nil {
				t.Errorf("invalid PATCH: %v", req)
				http.Error(w, "invalid", 400)
				return
			}
			if v := req["status"]; v != nil {
				_ = json.Unmarshal(v, &panel.Status)
			}
			if v := req["trafficLimitBytes"]; v != nil {
				_ = json.Unmarshal(v, &panel.Limit)
			}
			if v := req["trafficLimitStrategy"]; v != nil {
				_ = json.Unmarshal(v, &panel.Strategy)
			}
			if v := req["activeInternalSquads"]; v != nil {
				_ = json.Unmarshal(v, &panel.Squads)
			}
			writes++
		default:
			t.Errorf("unexpected request: %s %s", r.Method, r.URL.Path)
			http.NotFound(w, r)
			return
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"response": panel})
	}))
	defer srv.Close()
	store, err := state.Open(filepath.Join(t.TempDir(), "state.sqlite"))
	if err != nil {
		t.Fatal(err)
	}
	defer store.Close()
	eng := New(config.Config{BasicSquadUUID: basic, WhitelistSquadUUID: wl}, remnawave.New(srv.URL, "fake", time.Second), store, slog.New(slog.NewTextHandler(io.Discard, nil)))
	if err = eng.Handle(ctx, webhook.Event{Type: "user.limited", UserUUID: "42"}); err != nil {
		t.Fatal(err)
	}
	mu.Lock()
	if panel.Status != "ACTIVE" || panel.Limit != 0 || len(panel.Squads) != 1 || panel.Squads[0] != basic {
		t.Errorf("unexpected panel state: %+v", panel)
	}
	mu.Unlock()
	st, err := store.Get(ctx, "42", 0)
	if err != nil || st.WLState != state.WLBlocked || !st.WLOriginalLimit.Valid || st.WLOriginalLimit.Int64 != 100 {
		t.Fatalf("unexpected state: %+v %v", st, err)
	}
	eng.Reconcile(ctx)
	mu.Lock()
	if writes != 1 {
		t.Errorf("unexpected repeated patch: %d", writes)
	}
	mu.Unlock()
	if err = eng.Handle(ctx, webhook.Event{Type: "user.traffic_reset", UserUUID: "42"}); err != nil {
		t.Fatal(err)
	}
	mu.Lock()
	if panel.Limit != 100 || len(panel.Squads) != 2 || panel.Status != "ACTIVE" {
		t.Errorf("unexpected restore: %+v", panel)
	}
	mu.Unlock()
}
