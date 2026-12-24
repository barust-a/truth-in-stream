package eval

import (
	"fmt"
	"slices"
)

// minPairSimilarity is the similarity under which a statement is left unmatched
// rather than paired with a claim about something else. It was chosen on the
// sentences of TestPairStatementsOnRealSpeech. The app rewords claims, which lowers
// the similarity: review it on the first full analysis.
const minPairSimilarity = 0.35

// MediaPair is a statement the media checked and the app claim that repeats it,
// nil when none is close enough. IsManual tells that a person chose the claim.
type MediaPair struct {
	Statement MediaStatement
	Claim     *AppClaim
	IsManual  bool
}

// LoadManualPairs reads the corrections a person made to the pairing: a claim id
// for each statement id, or "" for a statement no claim repeats. An empty path
// means no correction.
func LoadManualPairs(path string) (map[string]string, error) {
	if path == "" {
		return map[string]string{}, nil
	}
	var manualPairs map[string]string
	if err := readJSON(path, &manualPairs); err != nil {
		return nil, fmt.Errorf("eval: manual pairs: %w", err)
	}
	return manualPairs, nil
}

// PairStatements finds, for each statement, the claim of the same speaker that
// shares the most distinctive words with it. manualPairs replaces that guess.
func PairStatements(reference MediaReference, claims []AppClaim, manualPairs map[string]string) ([]MediaPair, error) {
	if err := checkManualPairs(manualPairs, reference.Statements, claims); err != nil {
		return nil, err
	}
	rarity := newWordRarity(allTexts(reference.Statements, claims))
	pairs := make([]MediaPair, 0, len(reference.Statements))
	for _, statement := range reference.Statements {
		pair := MediaPair{Statement: statement}
		if claimID, isManual := manualPairs[statement.ID]; isManual {
			pair.Claim = findClaim(claims, claimID)
			pair.IsManual = true
		} else {
			pair.Claim = closestClaim(statement, claims, rarity)
		}
		pairs = append(pairs, pair)
	}
	return pairs, nil
}

func allTexts(statements []MediaStatement, claims []AppClaim) []string {
	texts := make([]string, 0, len(statements)+len(claims))
	for _, statement := range statements {
		texts = append(texts, statement.Text)
	}
	for _, claim := range claims {
		texts = append(texts, claim.Text)
	}
	return texts
}

func checkManualPairs(manualPairs map[string]string, statements []MediaStatement, claims []AppClaim) error {
	for statementID, claimID := range manualPairs {
		if !slices.ContainsFunc(statements, func(s MediaStatement) bool { return s.ID == statementID }) {
			return fmt.Errorf("eval: manual pair names unknown statement %q", statementID)
		}
		if claimID != "" && findClaim(claims, claimID) == nil {
			return fmt.Errorf("eval: statement %q is paired with unknown claim %q", statementID, claimID)
		}
	}
	return nil
}

func findClaim(claims []AppClaim, id string) *AppClaim {
	for i := range claims {
		if claims[i].ID == id {
			return &claims[i]
		}
	}
	return nil
}

// closestClaim returns the claim of the statement's speaker most similar to it, or
// nil when none is similar enough. An unnamed voice is never paired: it may be
// someone answering the statement.
func closestClaim(statement MediaStatement, claims []AppClaim, rarity wordRarity) *AppClaim {
	var closest *AppClaim
	highest := minPairSimilarity
	for i := range claims {
		claim := &claims[i]
		if !isNameOf(claim.Speaker, statement.Speaker) {
			continue
		}
		if similarity := rarity.similarity(statement.Text, claim.Text); similarity > highest {
			closest, highest = claim, similarity
		}
	}
	return closest
}

// isNameOf reports whether name is fullName or a part of it, such as the surname.
func isNameOf(name, fullName string) bool {
	nameWords, fullNameWords := tokenize(name), tokenize(fullName)
	for _, word := range nameWords {
		if !slices.Contains(fullNameWords, word) {
			return false
		}
	}
	return len(nameWords) > 0
}
