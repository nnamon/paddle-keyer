// Read-only FAT12 virtual disk for the keyer's settings page (fw 1.3.0). Nothing is stored: every sector is built
// on request from the page and readme compiled into the firmware, so the drive always matches the firmware.
// Layout, 512-byte sectors: 0 boot sector, 1 FAT, 2 root directory (16 entries), 3.. data (one sector per cluster).
#pragma once
#include <stdint.h>
#include <string.h>
#include "config_page.h"   // CONFIG_HTM: generated from ../config.html by ../make_page.py

namespace vdisk {
const uint32_t BLOCKS = 128, BLOCK = 512, DATA_LBA = 3;
const char README_TXT[] =
  "9V1NE paddle keyer\r\n\r\n"
  "Open CONFIG.HTM in Chrome or Edge and click Connect to change the keyer's settings.\r\n"
  "This drive appears only when the dit paddle is held while plugging in. It is read-only and\r\n"
  "is safe to unplug at any time.\r\n";

struct File { const char *name83; const char *data; uint32_t size; };
static const File FILES[] = {
  {"README  TXT", README_TXT, sizeof(README_TXT) - 1},
  {"CONFIG  HTM", CONFIG_HTM, sizeof(CONFIG_HTM) - 1},
};
const int NFILES = sizeof(FILES) / sizeof(FILES[0]);
inline uint32_t clusters(const File &f) { return (f.size + BLOCK - 1) / BLOCK; }
inline uint32_t firstCluster(int i) { uint32_t c = 2; for (int k = 0; k < i; k++) c += clusters(FILES[k]); return c; }
// fixed timestamp 2026-11-01 12:00:00 (FAT date/time fields)
const uint16_t FDATE = ((2026 - 1980) << 9) | (11 << 5) | 1, FTIME = (12 << 11);

inline void put16(uint8_t *p, uint16_t v) { p[0] = v; p[1] = v >> 8; }
inline void put32(uint8_t *p, uint32_t v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; }

inline void bootSector(uint8_t *b) {
  const uint8_t jmp[3] = {0xEB, 0x3C, 0x90};
  memcpy(b, jmp, 3); memcpy(b + 3, "MSDOS5.0", 8);
  put16(b + 11, BLOCK); b[13] = 1; put16(b + 14, 1); b[16] = 1;   // bytes/sector, sectors/cluster, reserved, FATs
  put16(b + 17, 16); put16(b + 19, BLOCKS); b[21] = 0xF8;          // root entries, total sectors, media
  put16(b + 22, 1); put16(b + 24, 1); put16(b + 26, 1);           // sectors/FAT, sectors/track, heads
  b[36] = 0x80; b[38] = 0x29; put32(b + 39, 0x9A1E1300);           // drive, boot signature, volume id
  memcpy(b + 43, "KEYER      ", 11); memcpy(b + 54, "FAT12   ", 8);
  b[510] = 0x55; b[511] = 0xAA;
}
inline void fatSet(uint8_t *f, uint32_t n, uint16_t v) {           // FAT12: 12-bit entries packed in pairs
  uint32_t o = n * 3 / 2;
  if (n & 1) { f[o] = (f[o] & 0x0F) | (v << 4); f[o + 1] = v >> 4; }
  else { f[o] = v; f[o + 1] = (f[o + 1] & 0xF0) | ((v >> 8) & 0x0F); }
}
inline void fatSector(uint8_t *f) {
  fatSet(f, 0, 0xFF8); fatSet(f, 1, 0xFFF);
  for (int i = 0; i < NFILES; i++) {
    uint32_t c = firstCluster(i), n = clusters(FILES[i]);
    for (uint32_t k = 0; k < n; k++) fatSet(f, c + k, k + 1 < n ? c + k + 1 : 0xFFF);
  }
}
inline void rootSector(uint8_t *d) {
  memcpy(d, "KEYER      ", 11); d[11] = 0x08;                       // volume label entry
  put16(d + 22, FTIME); put16(d + 24, FDATE);
  for (int i = 0; i < NFILES; i++) {
    uint8_t *e = d + 32 * (i + 1);
    memcpy(e, FILES[i].name83, 11); e[11] = 0x01;                  // read-only
    put16(e + 14, FTIME); put16(e + 16, FDATE); put16(e + 18, FDATE);
    put16(e + 22, FTIME); put16(e + 24, FDATE);
    put16(e + 26, firstCluster(i)); put32(e + 28, FILES[i].size);
  }
}
inline void readSector(uint32_t lba, uint8_t *buf) {
  memset(buf, 0, BLOCK);
  if (lba == 0) bootSector(buf);
  else if (lba == 1) fatSector(buf);
  else if (lba == 2) rootSector(buf);
  else if (lba >= DATA_LBA && lba < BLOCKS) {
    uint32_t c = lba - DATA_LBA + 2;
    for (int i = 0; i < NFILES; i++) {
      uint32_t c0 = firstCluster(i), n = clusters(FILES[i]);
      if (c >= c0 && c < c0 + n) {
        uint32_t off = (c - c0) * BLOCK, len = FILES[i].size - off;
        memcpy(buf, FILES[i].data + off, len < BLOCK ? len : BLOCK);
      }
    }
  }
}
inline bool fits() { return firstCluster(NFILES) - 2 <= BLOCKS - DATA_LBA; }
}  // namespace vdisk
