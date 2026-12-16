fn store(words: &[u8; 44]) -> [u8; 2] {
    let suffix = words[16] >> 4;
    let mask = (words[13] ^ words[14]) >> 4;
    [suffix ^ mask, ((mask << 1) | (mask >> 3)) & 15]
}
