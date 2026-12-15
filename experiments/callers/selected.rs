// Test-only observation immediately after search_quotient_join returns.
// Record the actual alternatives before the caller consumes the hit.
{
    let exact = |xy: &[[f64; 2]]| -> Vec<[u8; 2]> {
        xy.iter()
            .map(|p| {
                p.map(|x| {
                    assert_eq!(f64::from(x as u8), x);
                    x as u8
                })
            })
            .collect()
    };
    let bits = |xs: &[f32]| xs.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
    let result = joined.as_ref().expect("fixture requires a hit");
    let limits = JoinLimits::default();
    assert_eq!(islands.len(), 2);
    assert!(chart_seam_mask.iter().all(|&x| x == 0));
    for (f, island) in islands.iter().enumerate() {
        assert_eq!(island.options.len(), shift_deltas.len());
        for (i, &id) in atlas.module_facet.iter().enumerate() {
            assert_eq!(island.mask[i], u8::from(usize::from(id) == f + 1));
        }
        for (i, o) in island.options.iter().enumerate() {
            assert_eq!((o.du, o.dv), shift_deltas[i]);
            assert_eq!(o.prior_cost, if i == 0 { 0.0 } else { 0.35 });
            assert_eq!(bits(&o.grid.llr), bits(&shift_grids[i].llr));
        }
    }
    let shifts = shift_deltas.map(|(x, y)| [x, y]);
    std::println!(
        "\nOPTIONS {:?} {:?} {:?} {:?} {:?}",
        [limits.radius, limits.work, limits.retain, limits.verify],
        shifts,
        result.choices,
        [width, height, n],
        atlas.module_facet
    );
    std::println!(
        "JOININPUT {:?} {:?}",
        exact(&atlas.module_xy),
        bits(&base_soft.llr)
    );
    for (xy, grid) in shift_coords.iter().zip(&shift_grids) {
        std::println!("SHIFT {:?} {:?}", exact(xy), bits(&grid.llr));
    }
    std::println!(
        "JOINCHOICE {:?} {:?} {:?}",
        bits(&result.soft_grid.llr),
        result.payload.data_codewords,
        result.payload.raw_bytes
    );
}
