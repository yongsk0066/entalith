// Optional independent enumeration for check.py. Emit only the retained
// two bytes, in header order and then little-endian payload order.
package main

import (
	"encoding/binary"
	"hash/crc32"
	"os"
)

func main() {
	stream := make([]byte, 0, 2*65536*2)
	for _, header := range []byte("AB") {
		for x := 0; x < 65536; x++ {
			data := []byte{header, byte(x), byte(x >> 8)}
			tag := uint16(crc32.ChecksumIEEE(data))
			stream = binary.LittleEndian.AppendUint16(stream, tag)
		}
	}
	if _, err := os.Stdout.Write(stream); err != nil {
		panic(err)
	}
}
