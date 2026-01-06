'use strict';

const { Contract } = require('fabric-contract-api');

class ForensicChain extends Contract {

    // Algorithm 1: Evidence Creation (Updated with AI parameters)
    async CreateEvidence(ctx, evidenceID, caseID, description, aiModel, prediction, confidence, rawDataHash) {
        // 1. Check existence
        const exists = await this.EvidenceExists(ctx, evidenceID);
        if (exists) {
            throw new Error(`The evidence ${evidenceID} already exists`);
        }

        // 2. Get Creator Identity
        const clientMSPID = ctx.clientIdentity.getMSPID();

        // 3. Get Timestamp
        const txTimestamp = ctx.stub.getTxTimestamp();
        const timeString = new Date(txTimestamp.seconds.low * 1000).toISOString();

        // 4. Create Object with AI metadata
        const evidence = {
            evidenceID: evidenceID,
            caseID: caseID,
            description: description,
            aiModel: aiModel || '',
            prediction: prediction || '',
            confidence: confidence || '',
            rawDataHash: rawDataHash || '',
            creator: clientMSPID,
            owner: clientMSPID,
            transferChain: [clientMSPID],
            transferTime: [timeString]
        };

        // 5. Save to Ledger
        await ctx.stub.putState(evidenceID, Buffer.from(JSON.stringify(evidence)));
        return JSON.stringify(evidence);
    }

    // Algorithm 2: Evidence Transfer
    async TransferEvidence(ctx, evidenceID, newOwner) {
        const evidenceString = await ctx.stub.getState(evidenceID);
        if (!evidenceString || evidenceString.length === 0) {
            throw new Error(`The evidence ${evidenceID} does not exist`);
        }

        const evidence = JSON.parse(evidenceString.toString());
        const caller = ctx.clientIdentity.getMSPID();

        // Check Owner
        if (evidence.owner !== caller) {
            throw new Error(`Only the current owner ${evidence.owner} can transfer. Caller is ${caller}`);
        }

        // Update
        const txTimestamp = ctx.stub.getTxTimestamp();
        const timeString = new Date(txTimestamp.seconds.low * 1000).toISOString();

        evidence.owner = newOwner;
        evidence.transferChain.push(newOwner);
        evidence.transferTime.push(timeString);

        await ctx.stub.putState(evidenceID, Buffer.from(JSON.stringify(evidence)));
        return JSON.stringify(evidence);
    }

    // Algorithm 3: Evidence Deletion
    async DeleteEvidence(ctx, evidenceID) {
        const evidenceString = await ctx.stub.getState(evidenceID);
        if (!evidenceString || evidenceString.length === 0) {
            throw new Error(`The evidence ${evidenceID} does not exist`);
        }

        const evidence = JSON.parse(evidenceString.toString());
        const caller = ctx.clientIdentity.getMSPID();

        if (evidence.creator !== caller) {
            throw new Error(`Only the creator ${evidence.creator} can delete this evidence`);
        }

        await ctx.stub.deleteState(evidenceID);
        return `Evidence ${evidenceID} deleted successfully`;
    }

    // Algorithm 4: Evidence Display
    async ReadEvidence(ctx, evidenceID) {
        const evidenceString = await ctx.stub.getState(evidenceID);
        if (!evidenceString || evidenceString.length === 0) {
            throw new Error(`The evidence ${evidenceID} does not exist`);
        }
        return evidenceString.toString();
    }

    async EvidenceExists(ctx, evidenceID) {
        const evidenceJSON = await ctx.stub.getState(evidenceID);
        return evidenceJSON && evidenceJSON.length > 0;
    }
}

module.exports = ForensicChain;