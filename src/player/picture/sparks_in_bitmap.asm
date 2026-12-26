; ============================================================================
;  Sparks as pixels in the bitmap
; ============================================================================
SMALL_SPARK_LIFE        = 12            ; sparks that are older have only one pixel

; ----------------------------------------------------------------------------
; Draw spark X into the hidden buffer and remember what was there
!zone draw_spark
draw_spark
; ---- address of its cell
        lda spark_y,x
        lsr
        lsr
        lsr
        tay
        lda spark_x,x
        and #%01111100
        asl                     ; carry clear
        adc row_start_low,y
        sta target
        lda row_start_high,y
        adc #0
        ldy hidden_buffer
        beq .buffer_a
        ora #TO_BITMAP_B
.buffer_a
        sta target + 1
        lda spark_y,x           ; line in the cell: 0-6, because it is two lines high
        and #7
        cmp #7
        bne .fits
        lda #6
.fits   ora target
        sta target

; ---- its colour and pixel. The pixel is cleared first, because there may be
;      another colour in the background.
        lda spark_life,x        ; yellow, orange, red as it cools
        lsr
        lsr
        lsr
        tay
        lda spark_colours,y
        sta temp
        lda spark_x,x
        and #3
        tay
        lda pixel_masks,y
        eor #$ff
        sta spark_mask
        eor #$ff
        and temp
        sta temp

; ---- draw
        stx row                 ; free at the moment
        txa
        asl
        ldy hidden_buffer
        beq .save_for_a
        adc #SPARK_COUNT * 2
.save_for_a
        tax
        lda target
        sta spark_address,x
        lda target + 1
        sta spark_address + 1,x
        ldy #0
        lda (target),y
        sta spark_background,x
        and spark_mask
        ora temp
        sta (target),y
        iny
        lda (target),y
        sta spark_background + 1,x
        ldx row
        ldy spark_life,x
        cpy #SMALL_SPARK_LIFE
        bcc .done
        and spark_mask
        ora temp
        ldy #1
        sta (target),y
.done   rts
