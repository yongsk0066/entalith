fn store(words: &[u8; 44]) -> [u8; 2] {
    let suffix = words[16] >> 4;
    let a = words[13] >> 4;
    let b = words[14] >> 4;
    let mask = a ^ (((b << 3) | (b >> 1)) & 15);
    let tag = suffix ^ mask ^ 5;
    [tag, mask ^ (((mask << 1) | (mask >> 3)) & 15)]
}
