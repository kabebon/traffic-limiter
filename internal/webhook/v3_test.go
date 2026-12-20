package webhook

import (
	"context"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

type v3Capture chan Event

func (c v3Capture) Handle(_ context.Context, e Event) error { c <- e; return nil }
func TestV3NumericWebhook(t *testing.T) {
	for _, body := range []string{`{"event":"user.limited","data":{"id":42}}`, `{"event":"user.modified","data":{"userId":42}}`, `{"event":"user.modified","data":{"user":{"id":42}}}`, `{"event":"user.modified","userId":42}`} {
		c := make(v3Capture, 1)
		h := NewHandler("", c)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("POST", "/webhook", strings.NewReader(body)))
		if w.Code != 200 {
			t.Fatal(w.Code)
		}
		select {
		case e := <-c:
			if e.UserUUID != "42" {
				t.Fatalf("wrong id: %q", e.UserUUID)
			}
		case <-time.After(time.Second):
			t.Fatal("no event")
		}
	}
}
