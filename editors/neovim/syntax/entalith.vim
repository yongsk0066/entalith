if exists("b:current_syntax")
  finish
endif
syntax case match
syntax match entName /[A-Za-z][A-Za-z0-9_.]*/
syntax match entDeclaration /^\s*\zs\%(claim\|bridge\|compose\|derive\|module\|contract\|target\|branch\|certificate\|trace\|candidates\|schedule\|table\|filter\|graph\|focus\)\>/
syntax match entKeyword /^\s*\zs\%(point\|row\|axis\|groups\|arc\|reps\|alternative\|both\|erasures\|vertex\|map\|code\|read\|world\|take\|cancel\|split\|prune\|narrow\|pause\|resume\|call\|trap\|grow\|pages\|write\|byte\|mix\|witness\|observe\|project\|equation\|conclude\|import\)\>/
syntax keyword entUsing using nextgroup=entRule,entScreen skipwhite
syntax keyword entScreen symmetric directed contained
syntax keyword entModifier reviewed affine wasm sampling codebook address excess fixed movable anchor run revision encoding mask under sample band credits taps ideal owner head after keep returned conflict inconsistent id inputs for at gives observes impossible unique bits build abi invoke returns value equals over branches xor
syntax match entRule /[A-Za-z][A-Za-z0-9_]*/ contained
syntax match entNumber /\<[0-9]\+\>/
syntax match entOperator /[=(){};,]/
syntax match entComment /^\s*--.*$/
highlight default link entName Identifier
highlight default link entDeclaration Statement
highlight default link entKeyword Keyword
highlight default link entUsing Keyword
highlight default link entModifier Type
highlight default link entRule Function
highlight default link entScreen Type
highlight default link entNumber Number
highlight default link entOperator Delimiter
highlight default link entComment Comment
let b:current_syntax = "entalith"
