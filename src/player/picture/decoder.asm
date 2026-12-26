; ============================================================================
;  Decodes a flame frame into the hidden buffer
; ============================================================================
;  A frame consists of tile numbers, two for every cell: the upper and the
;  lower 4 x 4 pixels. A tile is 4 bytes, one per line. The dictionary has the
;  first bytes of all 256 tiles, then all second bytes, and so on.
;
;  The rows of four frames are interleaved: the numbers for a row of cells are
;  8 bytes apart, just like the cells in the bitmap. So one index register is
;  enough for both.
; ============================================================================
!zone decode_frame
decode_frame
        ldx frame
!ifndef PRG {
        ldy scene
        lda scene_banks,y
        clc
        adc frame_bank,x
        sta ROM_BANK
}
        lda frame_low,x
        sta frame_address
        lda frame_high,x
        sta frame_address + 1

        ldx #FIRE_ROWS - 1
.row    stx row
        lda row_last_offset,x
        cmp #$ff
        bne .row_is_used
        jmp .next_row           ; nothing ever burns here

; ---- set the addresses in the loop below
.row_is_used
        lda frame_address
        clc
        adc row_source_low,x
        sta .upper_tile + 1
        lda frame_address + 1
        adc row_source_high,x
        sta .upper_tile + 2
        lda .upper_tile + 1     ; the lower tiles are one byte further
        adc #1
        sta .lower_tile + 1
        lda .upper_tile + 2
        adc #0
        sta .lower_tile + 2

        lda row_dictionary,x
        sta .load_0 + 2
        sta .load_4 + 2
        adc #1
        sta .load_1 + 2
        sta .load_5 + 2
        adc #1
        sta .load_2 + 2
        sta .load_6 + 2
        adc #1
        sta .load_3 + 2
        sta .load_7 + 2

        lda row_target_low,x    ; a multiple of 8: ORA and EOR count from 0 to 7
        sta .store_0 + 1
        ora #1
        sta .store_1 + 1
        eor #3
        sta .store_2 + 1
        ora #1
        sta .store_3 + 1
        eor #7
        sta .store_4 + 1
        ora #1
        sta .store_5 + 1
        eor #3
        sta .store_6 + 1
        ora #1
        sta .store_7 + 1

        lda row_target_high,x
        ldy hidden_buffer
        beq .set_target_high
        ora #TO_BITMAP_B
.set_target_high
        sta .store_0 + 2
        sta .store_1 + 2
        sta .store_2 + 2
        sta .store_3 + 2
        sta .store_4 + 2
        sta .store_5 + 2
        sta .store_6 + 2
        sta .store_7 + 2

; ---- draw the row from right to left
        lda row_last_offset,x
        tax
        sec
.upper_tile
        ldy $ffff,x
.load_0 lda DICTIONARIES,y
.store_0
        sta $ffff,x
.load_1 lda DICTIONARIES + $100,y
.store_1
        sta $ffff,x
.load_2 lda DICTIONARIES + $200,y
.store_2
        sta $ffff,x
.load_3 lda DICTIONARIES + $300,y
.store_3
        sta $ffff,x
.lower_tile
        ldy $ffff,x
.load_4 lda DICTIONARIES,y
.store_4
        sta $ffff,x
.load_5 lda DICTIONARIES + $100,y
.store_5
        sta $ffff,x
.load_6 lda DICTIONARIES + $200,y
.store_6
        sta $ffff,x
.load_7 lda DICTIONARIES + $300,y
.store_7
        sta $ffff,x
        txa
        sbc #8                  ; the carry stays set until the row is done
        tax
        bcs .upper_tile

        ldx row
.next_row
        dex
        bmi .done
        jmp .row
.done   rts
