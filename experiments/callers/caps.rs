// Test-only extension of quotient_join::caps, using its synthetic option tables.
#[test]
fn entalith_caps() {
    for (screen, collide, keep, verify) in [
        (false, false, 64, 12),
        (false, false, 64, 81),
        (false, false, 81, 12),
        (false, false, 81, 81),
        (true, false, 64, 12),
        (true, true, 64, 12),
    ] {
        let (r, hit, expected) = if screen {
            stress::<9, true>(collide, keep, verify)
        } else {
            stress::<9, false>(collide, keep, verify)
        };
        assert_eq!(r.status, JoinStatus::Feasible);
        assert_eq!(r.strict_matches, 81);
        assert_eq!(r.strict_collisions, if collide { 80 } else { 0 });
        assert!(!r.search_complete && !r.ledger_stop && !r.budget_stop);
        let clipped = !screen && (keep < 81 || verify < 81);
        assert_eq!(hit.is_none(), clipped);
        assert_eq!(r.clipped, clipped);
        if !screen {
            assert_eq!(r.verified, keep.min(verify));
            assert_eq!(r.dropped, 81 - keep);
            assert_eq!(r.unverified, keep.saturating_sub(verify));
        }
        let (mut choices, mut payload) = (Vec::new(), Vec::new());
        if let Some(h) = hit {
            assert_eq!(h.choices, [8, 8]);
            assert_eq!(h.payload.raw_bytes, expected);
            let decoded =
                crate::decode_soft_grid(&h.soft_grid, true).expect("decode the returned grid");
            assert_eq!(decoded.raw_bytes, h.payload.raw_bytes);
            choices = h.choices;
            payload = h.payload.raw_bytes;
        }
        println!(
            "CAP {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?}",
            format!("{:?}", r.status),
            screen,
            collide,
            [keep, verify],
            r.clipped,
            r.search_complete,
            r.budget_stop,
            r.ledger_stop,
            [
                r.strict_matches,
                r.strict_collisions,
                r.syntax_checked,
                r.syntax_rejected,
                r.exact_matches,
                r.verified,
                r.dropped,
                r.unverified
            ],
            choices,
            payload
        );
    }
}
