package eval

import "testing"

func TestDistinctWordsJoinsGroupedFigures(t *testing.T) {
	t.Parallel()
	for text, want := range map[string]string{
		"14.500 emplois":     "14500",
		"1 200 000 emplois":  "1200000",
		"2017 600 milliards": "600",
		"5,5 millions":       "5,5",
	} {
		if !distinctWords(text)[want] {
			t.Errorf("distinctWords(%q) = %v, want it to hold %q", text, distinctWords(text), want)
		}
	}
}
