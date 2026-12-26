  // A single PNG carries the transparent frame and two sticker poses.
  // The original video drives timestamps, even when there is no audio.
  if(brand && mask.orbit===true){
   const src=audio?'['+audio+']aresample=48000,aformat=channel_layouts=stereo,apad':'anullsrc=r=48000:cl=stereo'
   return {video,areas,total:d,orbit:true,
    audio:src+',atrim=end_sample='+length+',asetpts=N/SR/TB,apad[sound]',
    layout:[
     '[clean]split[fill][subject]',
     '[fill]scale=60:50:flags=area,boxblur=4:2,scale=696:584:flags=fast_bilinear,setsar=1,format=yuv420p[back]',
     '[subject]scale=696:584:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos,setsar=1,format=yuv420p[front]',
     '[back][front]overlay=(W-w)/2:(H-h)/2:shortest=1,pad=720:1280:12:472[window]',
     '[1:v:0]format=rgba,split=3[sheet][a][b]',
     '[sheet]crop=720:1280:0:0,format=yuva420p[matte]',
     '[window][matte]overlay=0:0:repeatlast=1,setsar=1[composed]'
    ].join(';'),
    // Add the silent sticker after title cards so it never disappears.
    sticker:[
     '[a]crop=720:420:0:1280,format=yuva420p[pose1]',
     '[b]crop=720:420:0:1700,format=yuva420p[pose2]',
     "[timeline][pose1]overlay=x=0:y='28+8*sin(3*t)':eval=frame:enable='lt(mod(n,180),90)'[first]",
     "[first][pose2]overlay=x=0:y='28+8*sin(3*t)':eval=frame:enable='gte(mod(n,180),90)',fps=30,format=yuv420p[branded]"
    ].join(';')}
  }
