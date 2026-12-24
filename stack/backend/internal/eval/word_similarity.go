package eval

import (
	"math"
	"regexp"
)

// groupedFigure matches a figure in groups of three digits: "14.500", "1 200 000".
var groupedFigure = regexp.MustCompile(`\b\d{1,3}([.\s\x{a0}\x{202f}]\d{3})+\b`)

var nonDigit = regexp.MustCompile(`\D`)

// wordRarity weighs each word by how few texts use it, so that two texts are
// close because they share "Touquet", not because they share "vous".
type wordRarity map[string]float64

func newWordRarity(texts []string) wordRarity {
	textsUsing := make(map[string]float64)
	for _, text := range texts {
		for word := range distinctWords(text) {
			textsUsing[word]++
		}
	}
	rarity := make(wordRarity, len(textsUsing))
	for word, count := range textsUsing {
		rarity[word] = math.Log(1 + float64(len(texts))/count)
	}
	return rarity
}

// similarity is the cosine similarity of two texts' rarity-weighted words. It is
// rounded because the last digits of a sum over a map change from run to run,
// which would pick a random winner between two equally close claims.
func (r wordRarity) similarity(a, b string) float64 {
	return math.Round(cosine(r.weigh(a), r.weigh(b))*1e6) / 1e6
}

func (r wordRarity) weigh(text string) map[string]float64 {
	weights := make(map[string]float64)
	for word := range distinctWords(text) {
		weights[word] = r[word]
	}
	return weights
}

func distinctWords(text string) map[string]bool {
	words := make(map[string]bool)
	ungrouped := groupedFigure.ReplaceAllStringFunc(text, func(figure string) string {
		return nonDigit.ReplaceAllString(figure, "")
	})
	for _, word := range tokenize(ungrouped) {
		words[word] = true
	}
	return words
}
