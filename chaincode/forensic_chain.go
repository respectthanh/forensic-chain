package main

import (
	"encoding/json"
	"fmt"
	"time"

	"github.com/hyperledger/fabric-contract-api-go/contractapi"
)

// SmartContract defines the smart contract structure
type SmartContract struct {
	contractapi.Contract
}

// Evidence data structure based on the Paper [cite: 330]
// Updated to include AI/ML Detection Results
type Evidence struct {
	EvidenceID    string   `json:"evidenceID"`    // Hash(Digital Evidence + Nonce)
	CaseID        string   `json:"caseID"`        // Unique Case ID
	Description   string   `json:"description"`   // Description of the evidence
	Creator       string   `json:"creator"`       // Identity of the creator (MSP ID)
	Owner         string   `json:"owner"`         // Identity of the current owner
	
	// AI/ML Fields (New)
	AIModel       string   `json:"aiModel"`       // Algorithm used (e.g., "RandomForest", "CNN-1D")
	Prediction    string   `json:"prediction"`    // Result (e.g., "Normal", "DDoS Attack")
	Confidence    string   `json:"confidence"`    // Accuracy confidence (e.g., "98.5%")
	RawDataHash   string   `json:"rawDataHash"`   // Hash of the original csv row (integrity check)
	
	TransferChain []string `json:"transferChain"` // Array of previous owners addresses [cite: 338]
	TransferTime  []string `json:"transferTime"`  // Array of transfer timestamps [cite: 338]
}

// Algorithm 1: Evidence Creation [cite: 360, 361]
// Updated Input: Added aiModel, prediction, confidence, rawDataHash
func (s *SmartContract) CreateEvidence(ctx contractapi.TransactionContextInterface, evidenceID string, caseID string, description string, aiModel string, prediction string, confidence string, rawDataHash string) error {
	
	// 1. Check if evidence exists (to ensure integrity) [cite: 347]
	exists, err := s.EvidenceExists(ctx, evidenceID)
	if err != nil {
		return err
	}
	if exists {
		return fmt.Errorf("the evidence %s already exists", evidenceID)
	}

	// 2. Get the identity of the submitter (Creator)
	clientMSPID, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return fmt.Errorf("failed to get client identity: %v", err)
	}

	// 3. Get Transaction Timestamp for TransferTime
	txTimestamp, err := ctx.GetStub().GetTxTimestamp()
	if err != nil {
		return fmt.Errorf("failed to get transaction timestamp: %v", err)
	}
	timeString := time.Unix(txTimestamp.Seconds, int64(txTimestamp.Nanos)).String()

	// 4. Set attributes, Creator, Owner, and initialize arrays [cite: 361]
	evidence := Evidence{
		EvidenceID:    evidenceID,
		CaseID:        caseID,
		Description:   description,
		Creator:       clientMSPID,
		Owner:         clientMSPID, // Creator is the first owner
		
		// Map new AI fields
		AIModel:       aiModel,
		Prediction:    prediction,
		Confidence:    confidence,
		RawDataHash:   rawDataHash,

		TransferChain: []string{clientMSPID},
		TransferTime:  []string{timeString},
	}

	evidenceJSON, err := json.Marshal(evidence)
	if err != nil {
		return err
	}

	// 5. Push to Ledger
	return ctx.GetStub().PutState(evidenceID, evidenceJSON)
}

// Algorithm 2: Evidence Transfer [cite: 362, 363, 364]
// Input: Evidence ID, New Owner Address (MSP ID)
func (s *SmartContract) TransferEvidence(ctx contractapi.TransactionContextInterface, evidenceID string, newOwner string) error {

	// 1. Read Evidence from Ledger
	evidenceJSON, err := ctx.GetStub().GetState(evidenceID)
	if err != nil {
		return fmt.Errorf("failed to read from world state: %v", err)
	}
	if evidenceJSON == nil {
		return fmt.Errorf("the evidence %s does not exist", evidenceID)
	}

	var evidence Evidence
	err = json.Unmarshal(evidenceJSON, &evidence)
	if err != nil {
		return err
	}

	// 2. Check if the caller is the CURRENT OWNER [cite: 349]
	caller, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return fmt.Errorf("failed to get client identity: %v", err)
	}

	if evidence.Owner != caller {
		return fmt.Errorf("only the current owner %s can transfer this evidence, caller is %s", evidence.Owner, caller)
	}

	// 3. Update Owner, Push to TransferChain, Push to TransferTime [cite: 350, 364]
	txTimestamp, _ := ctx.GetStub().GetTxTimestamp()
	timeString := time.Unix(txTimestamp.Seconds, int64(txTimestamp.Nanos)).String()

	evidence.Owner = newOwner
	evidence.TransferChain = append(evidence.TransferChain, newOwner)
	evidence.TransferTime = append(evidence.TransferTime, timeString)

	updatedEvidenceJSON, err := json.Marshal(evidence)
	if err != nil {
		return err
	}

	return ctx.GetStub().PutState(evidenceID, updatedEvidenceJSON)
}

// Algorithm 3: Evidence Deletion [cite: 365, 366, 367]
// Input: Evidence ID
func (s *SmartContract) DeleteEvidence(ctx contractapi.TransactionContextInterface, evidenceID string) error {

	// 1. Read Evidence
	evidenceJSON, err := ctx.GetStub().GetState(evidenceID)
	if err != nil {
		return fmt.Errorf("failed to read from world state: %v", err)
	}
	if evidenceJSON == nil {
		return fmt.Errorf("the evidence %s does not exist", evidenceID)
	}

	var evidence Evidence
	err = json.Unmarshal(evidenceJSON, &evidence)
	if err != nil {
		return err
	}

	// 2. Check if Caller is the CREATOR [cite: 352, 367]
	caller, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return fmt.Errorf("failed to get client identity: %v", err)
	}

	if evidence.Creator != caller {
		return fmt.Errorf("only the creator %s can delete this evidence", evidence.Creator)
	}

	// 3. Remove Evidence from Ledger [cite: 353]
	return ctx.GetStub().DelState(evidenceID)
}

// Algorithm 4: Evidence Display [cite: 368, 369]
// Input: Evidence ID
func (s *SmartContract) ReadEvidence(ctx contractapi.TransactionContextInterface, evidenceID string) (*Evidence, error) {
	
	evidenceJSON, err := ctx.GetStub().GetState(evidenceID)
	if err != nil {
		return nil, fmt.Errorf("failed to read from world state: %v", err)
	}
	if evidenceJSON == nil {
		return nil, fmt.Errorf("the evidence %s does not exist", evidenceID)
	}

	var evidence Evidence
	err = json.Unmarshal(evidenceJSON, &evidence)
	if err != nil {
		return nil, err
	}

	return &evidence, nil
}

// Helper Function: Check existence
func (s *SmartContract) EvidenceExists(ctx contractapi.TransactionContextInterface, evidenceID string) (bool, error) {
	evidenceJSON, err := ctx.GetStub().GetState(evidenceID)
	if err != nil {
		return false, fmt.Errorf("failed to read from world state: %v", err)
	}
	return evidenceJSON != nil, nil
}

// Helper Function: Get All Evidence
func (s *SmartContract) GetAllEvidence(ctx contractapi.TransactionContextInterface) ([]*Evidence, error) {
	resultsIterator, err := ctx.GetStub().GetStateByRange("", "")
	if err != nil {
		return nil, err
	}
	defer resultsIterator.Close()

	var evidences []*Evidence
	for resultsIterator.HasNext() {
		queryResponse, err := resultsIterator.Next()
		if err != nil {
			return nil, err
		}

		var evidence Evidence
		err = json.Unmarshal(queryResponse.Value, &evidence)
		if err != nil {
			return nil, err
		}
		evidences = append(evidences, &evidence)
	}

	return evidences, nil
}

func main() {
	chaincode, err := contractapi.NewChaincode(&SmartContract{})
	if err != nil {
		fmt.Printf("Error creating Forensic-Chain chaincode: %s", err.Error())
		return
	}

	if err := chaincode.Start(); err != nil {
		fmt.Printf("Error starting Forensic-Chain chaincode: %s", err.Error())
	}
}