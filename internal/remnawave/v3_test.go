package remnawave

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestV3NumericUser(t *testing.T) {
	const response = `{"response":{"id":42,"status":"ACTIVE","activeInternalSquads":[{"uuid":"basic"}],"userTraffic":{"usedTrafficBytes":123}}}`
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "PATCH" {
			var b map[string]json.RawMessage
			if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
				t.Error(err)
			}
			if string(b["id"]) != "42" || b["uuid"] != nil || string(b["trafficLimitBytes"]) != "0" {
				t.Errorf("bad patch: %v", b)
			}
		} else if r.URL.Path != "/api/users/42" {
			t.Errorf("path: %s", r.URL.Path)
		}
		w.Write([]byte(response))
	}))
	defer srv.Close()
	c := New(srv.URL, "test", time.Second)
	u, err := c.GetUser(context.Background(), "42")
	if err != nil || u.UUID != "42" || u.ID != 42 || u.UsedBytes != 123 {
		t.Fatalf("user: %+v %v", u, err)
	}
	zero := int64(0)
	if _, err = c.PatchUser(context.Background(), u.UUID, nil, nil, &zero, nil); err != nil {
		t.Fatal(err)
	}
}
