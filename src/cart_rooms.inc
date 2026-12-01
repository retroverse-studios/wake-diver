; One room: the dive, with its own kernel (cart_fixed.inc).
RoomSlice  .byte SL_MENU
RoomInitLo .byte <(InitAny-1)       ; these send it on to the wreck's own (cart_fixed.inc)
RoomInitHi .byte >(InitAny-1)
RoomWorkLo .byte <(WorkAny-1)
RoomWorkHi .byte >(WorkAny-1)
RoomKernLo .byte <(WkKernel-1)
RoomKernHi .byte >(WkKernel-1)
