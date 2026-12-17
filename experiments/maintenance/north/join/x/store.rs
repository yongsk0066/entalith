fn store(words: &[u8; 44]) -> [u8; 2] {
    let suffix = words[16] >> 4;
    let a = words[13] >> 4;
    let b = words[14] >> 4;
    let mask = a ^ (((b << 1) | (b >> 3)) & 15);
    let tag = suffix ^ mask ^ 9;
    let check = mask ^ (mask >> 1);
    [check | ((a & 2) << 3), tag]
}
