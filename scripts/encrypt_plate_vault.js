#!/usr/bin/env node
/**
 * Encrypts local plaintext plate_cost_explorer.json into client-side decryptable
 * AES-256-GCM ciphertext (clover_api/analytics/plate_cost_vault.enc.json) using
 * DATA_VAULT_KEY / PLATE_VAULT_PASSPHRASE from .env (PBKDF2-HMAC-SHA256, 600,000 iterations).
 * Never prints, logs, or embeds the passphrase or plaintext financial data.
 */
'use strict';

const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const BASE_DIR = path.resolve(__dirname, '..');
const ENV_PATH = path.join(BASE_DIR, '.env');
const SRC_JSON = path.join(BASE_DIR, 'data', 'reports', 'plate_cost_explorer.json');
const OUT_ENC = path.join(BASE_DIR, 'clover_api', 'analytics', 'plate_cost_vault.enc.json');

function loadVaultKey() {
  const envMap = {};
  if (fs.existsSync(ENV_PATH)) {
    const lines = fs.readFileSync(ENV_PATH, 'utf8').split(/\r?\n/);
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith('#')) continue;
      for (const k of ['PLATE_VAULT_PASSPHRASE', 'DATA_VAULT_KEY']) {
        if (trimmed.startsWith(k + '=')) {
          let val = trimmed.slice(k.length + 1).trim();
          if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
            val = val.slice(1, -1);
          }
          if (val) envMap[k] = val;
        }
      }
    }
  }
  const passphrase = (process.env.PLATE_VAULT_PASSPHRASE || envMap.PLATE_VAULT_PASSPHRASE || '').trim();
  const masterKey = (process.env.DATA_VAULT_KEY || envMap.DATA_VAULT_KEY || '').trim();
  if (!passphrase) {
    throw new Error('PLATE_VAULT_PASSPHRASE is required (master DATA_VAULT_KEY fallback is disabled for public vault security).');
  }
  if (masterKey && passphrase === masterKey) {
    throw new Error('PLATE_VAULT_PASSPHRASE must be distinct from master DATA_VAULT_KEY.');
  }
  return passphrase;
}

function main() {
  if (!fs.existsSync(SRC_JSON)) {
    throw new Error(`Missing plaintext source: ${SRC_JSON}`);
  }
  const passphrase = loadVaultKey();
  const plaintext = fs.readFileSync(SRC_JSON, 'utf8');

  const iterations = 600000;
  const salt = crypto.randomBytes(16);
  const iv = crypto.randomBytes(12);
  const key = crypto.pbkdf2Sync(passphrase, salt, iterations, 32, 'sha256');

  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const encBuf = Buffer.concat([cipher.update(plaintext, 'utf8'), cipher.final()]);
  const authTag = cipher.getAuthTag();
  // Web Crypto API expects ciphertext || 16-byte authTag concatenated
  const combined = Buffer.concat([encBuf, authTag]);

  const payload = {
    v: 2,
    format_version: 'v2-gcm-600k',
    alg: 'AES-256-GCM',
    kdf: 'PBKDF2-SHA256',
    iterations,
    salt_b64: salt.toString('base64'),
    iv_b64: iv.toString('base64'),
    ciphertext_b64: combined.toString('base64'),
  };

  fs.writeFileSync(OUT_ENC, JSON.stringify(payload, null, 2) + '\n', { mode: 0o644 });
  console.log(`[VAULT] Encrypted plate_cost_explorer.json -> ${path.relative(BASE_DIR, OUT_ENC)} (AES-256-GCM, ${combined.length} bytes ciphertext)`);
}

main();
