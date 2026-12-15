// Enter the same scope as the two stress calls. Capture the complete
// synthetic option space. Its only possible LLR magnitudes here are 10.
{
    if !SCREEN && !collide && K == 9 && errors == 0 && !partial {
        let signs = |grid: &SoftGrid| {
            assert_eq!(grid.size, n);
            assert_eq!(grid.llr.len(), n * n);
            grid.llr
                .iter()
                .map(|&v| {
                    assert!(v == -10.0 || v == 10.0);
                    u8::from(v < 0.)
                })
                .collect::<Vec<_>>()
        };
        let mut encoded = Vec::new();
        for island in &islands {
            assert_eq!(island.options.len(), K);
            for (i, opt) in island.options.iter().enumerate() {
                assert_eq!((opt.du, opt.dv, opt.prior_cost), (i as i8, 0, i as f32));
                encoded.push(signs(opt.grid));
            }
        }
        assert!(erase.iter().all(|&x| x == 0));
        std::println!(
            "\nTABLE {:?} {:?} {:?} {:?}",
            [retain, verify],
            signs(&base),
            masks,
            encoded
        );
        if let Some(found) = &hit {
            std::println!(
                "LATE {:?} {:?} {:?} {:?}",
                found.choices,
                signs(&found.soft_grid),
                found.payload.data_codewords,
                found.payload.raw_bytes
            );
        }
    }
}
